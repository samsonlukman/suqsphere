import hashlib
import hmac
import json
import logging
import uuid
from decimal import Decimal
from datetime import datetime, time

from django.conf import settings
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from network.embedly_client import EmbedlyAPIError, EmbedlyClient
from network.embedly_operator import user_can_embedly_wallet_payout
from network.embedly_payout_client import (
    EmbedlyPayoutAPIError,
    EmbedlyPayoutClient,
    parse_initiate_transaction_reference,
)
from network.embedly_payout_service import (
    get_cached_banks_list,
    resolve_destination_account,
    verify_destination_account,
)
from network.embedly_service import (
    list_organization_wallets_for_operator,
    nigerian_states_for_api,
    provision_embedly_wallet,
    user_for_org_virtual_account,
    wallet_status_for_user,
)

from network.models import EmbedlyPayoutTransfer, User, WalletHistoryEvent

logger = logging.getLogger(__name__)

# Bump when legal text changes; client sends this on consent + provision.
WALLET_TERMS_VERSION = "2026-02-20"


def _parse_date_range(request):
    start_raw = (request.query_params.get("start_date") or "").strip()
    end_raw = (request.query_params.get("end_date") or "").strip()
    start_dt = None
    end_dt = None
    try:
        if start_raw:
            start_dt = timezone.make_aware(datetime.combine(datetime.strptime(start_raw, "%Y-%m-%d").date(), time.min))
        if end_raw:
            end_dt = timezone.make_aware(datetime.combine(datetime.strptime(end_raw, "%Y-%m-%d").date(), time.max))
    except ValueError:
        raise ValueError("Date format must be YYYY-MM-DD.")
    if start_dt and end_dt and start_dt > end_dt:
        raise ValueError("start_date cannot be after end_date.")
    return start_dt, end_dt


def _history_rows(qs):
    rows = []
    for e in qs:
        rows.append(
            {
                "id": e.id,
                "direction": e.direction,
                "amount": str(e.amount),
                "currency": e.currency,
                "source": e.source,
                "reference": e.reference,
                "note": e.note,
                "metadata": e.metadata if isinstance(e.metadata, dict) else {},
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
        )
    return rows


def _map_embedly_history_rows(payload_rows):
    out = []
    for idx, r in enumerate(payload_rows or []):
        if not isinstance(r, dict):
            continue
        indicator = str(r.get("debitCreditIndicator") or "").strip().upper()
        direction = "debit" if indicator == "D" else "credit"
        created_raw = r.get("dateCreated")
        created_at = None
        if isinstance(created_raw, str) and created_raw.strip():
            s = created_raw.strip().replace("Z", "+00:00")
            try:
                dt = datetime.fromisoformat(s)
                if timezone.is_naive(dt):
                    dt = timezone.make_aware(dt)
                created_at = dt.isoformat()
            except ValueError:
                created_at = created_raw
        ref = str(r.get("transactionReference") or r.get("transactionId") or "")[:128]
        out.append(
            {
                "id": f"embedly-{idx}-{ref or 'ref'}",
                "direction": direction,
                "amount": str(r.get("amount") if r.get("amount") is not None else ""),
                "currency": "NGN",
                "source": "embedly_wallet_history",
                "reference": ref,
                "note": (str(r.get("remarks") or "").strip() or "Wallet transaction"),
                "metadata": {
                    "embedly_id": r.get("id"),
                    "account_number": r.get("accountNumber"),
                    "balance": r.get("balance"),
                },
                "created_at": created_at,
            }
        )
    return out


def _org_hub_account_digits() -> str:
    """10-digit org hub VA from env (legacy fallback for older app builds)."""
    raw = (getattr(settings, "EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER", None) or "").strip()
    return "".join(c for c in str(raw) if c.isdigit())[:10]


def _embedly_webhook_signing_key() -> str:
    return (
        (getattr(settings, "EMBEDLY_PAYOUT_API_KEY", None) or getattr(settings, "EMBEDLY_API_KEY", None) or "")
        .strip()
    )


def _verify_embedly_webhook_signature(raw_body: bytes, signature: str | None) -> bool:
    key = _embedly_webhook_signing_key()
    if not key or not signature:
        return False
    mac = hmac.new(key.encode("utf-8"), raw_body, hashlib.sha512)
    digest = mac.hexdigest()
    try:
        return hmac.compare_digest(digest.lower(), signature.strip().lower())
    except Exception:
        return False


def _persist_embedly_error(user, exc: EmbedlyAPIError) -> None:
    msg = str(exc)[:2000]
    type(user).objects.filter(pk=user.pk).update(embedly_last_error=msg)


def _state_display(user) -> str:
    st = getattr(user, "state", None) or ""
    if not st:
        return ""
    try:
        return user.get_state_display()
    except Exception:
        return str(st)


class EmbedlyWalletStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(wallet_status_for_user(request.user))


class EmbedlyWalletPrefillView(APIView):
    """Profile hints for simplified wallet/customer creation."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        u = request.user
        state_label = _state_display(u)
        country = (u.country or "Nigeria").strip()
        default_addr = ", ".join(x for x in [state_label, country] if x)
        return Response(
            {
                "terms_version": WALLET_TERMS_VERSION,
                "terms_accepted": bool(getattr(u, "embedly_wallet_terms_accepted_at", None)),
                "nigerian_states": nigerian_states_for_api(),
                "suggested": {
                    "firstName": (u.first_name or "").strip(),
                    "middleName": "NMN",
                    "lastName": (u.last_name or "").strip(),
                    "emailAddress": (u.email or "").strip(),
                    "mobileNumber": (u.phone_number or "").strip(),
                    "city": (getattr(u, "state", None) or "").strip(),
                    "walletName": (u.username or "").strip(),
                },
                "wallet": {
                    "provisioned": bool(u.embedly_wallet_id),
                    "virtual_account_number": u.embedly_virtual_account_number,
                    "virtual_bank_name": u.embedly_virtual_bank_name,
                },
            }
        )


class EmbedlyWalletConsentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not request.data.get("accepted"):
            return Response({"detail": "You must set accepted to true."}, status=400)
        version = (request.data.get("terms_version") or WALLET_TERMS_VERSION).strip()[:32]
        User.objects.filter(pk=request.user.pk).update(
            embedly_wallet_terms_accepted_at=timezone.now(),
            embedly_wallet_terms_version=version,
        )
        return Response({"ok": True, "terms_version": version})


class EmbedlyWalletProvisionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Optional simplified profile overrides from app wallet screen.
        # Users can edit these values before provisioning; we persist core identity fields on User.
        first_name = (request.data.get("firstName") or "").strip()
        last_name = (request.data.get("lastName") or "").strip()
        email = (request.data.get("emailAddress") or "").strip()
        mobile = (request.data.get("mobileNumber") or "").strip()
        updates = {}
        if first_name:
            updates["first_name"] = first_name[:150]
        if last_name:
            updates["last_name"] = last_name[:150]
        if email:
            updates["email"] = email[:254]
        if mobile:
            updates["phone_number"] = mobile[:20]
        if updates:
            User.objects.filter(pk=request.user.pk).update(**updates)
            request.user.refresh_from_db()
        customer_profile = {
            "middleName": (request.data.get("middleName") or "").strip(),
            "dob": (request.data.get("dob") or "").strip(),
            "city": (request.data.get("city") or "").strip(),
            "address": (request.data.get("address") or "").strip(),
        }
        try:
            data = provision_embedly_wallet(request.user, customer_profile=customer_profile)
        except EmbedlyAPIError as e:
            _persist_embedly_error(request.user, e)
            code = e.status_code or 502
            if code < 400:
                code = 502
            return Response(
                {"detail": str(e), "payload": e.payload},
                status=code,
            )
        return Response({"ok": True, **data})


class EmbedlyWalletOperatorMetaView(APIView):
    """Whether the current user may use operator-only wallet payout APIs."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        u = request.user
        return Response(
            {
                "can_embedly_wallet_payout": user_can_embedly_wallet_payout(u),
                "is_staff": bool(u.is_staff),
            }
        )


class EmbedlyWalletOperatorAuthView(APIView):
    """Second-step password gate for operator payout navigation."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        expected = (getattr(settings, "EMBEDLY_OPERATOR_ACCESS_PASSWORD", "") or "").strip()
        if not expected:
            return Response({"detail": "Operator access password is not configured."}, status=503)
        # JSON body: { "password": "..." } — trim to match .env / mobile paste quirks.
        provided = str(request.data.get("password") or "").strip()
        if len(provided) != len(expected):
            return Response({"detail": "Invalid password."}, status=401)
        ok = hmac.compare_digest(provided, expected)
        if not ok:
            return Response({"detail": "Invalid password."}, status=401)
        return Response({"ok": True})


class EmbedlyWalletPayoutUsersView(APIView):
    """List SuqSphere users who have an Embedly wallet (virtual account) — operator only."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        q = (request.query_params.get("q") or "").strip()
        qs = (
            User.objects.filter(embedly_wallet_id__isnull=False)
            .exclude(embedly_wallet_id="")
            .filter(embedly_virtual_account_number__isnull=False)
            .exclude(embedly_virtual_account_number="")
        )
        if q:
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(email__icontains=q)
            )
        qs = qs.order_by("-id")[:120]
        users = []
        for u in qs:
            van = str(u.embedly_virtual_account_number or "")
            users.append(
                {
                    "id": u.pk,
                    "username": u.username,
                    "first_name": u.first_name or "",
                    "last_name": u.last_name or "",
                    "virtual_account_last4": van[-4:] if len(van) >= 4 else van,
                }
            )
        return Response({"users": users})


class EmbedlyWalletHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        direction = (request.query_params.get("direction") or "all").strip().lower()
        if direction not in ("all", "credit", "debit"):
            return Response({"detail": "direction must be one of: all, credit, debit."}, status=400)
        try:
            start_dt, end_dt = _parse_date_range(request)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)

        account_number = (request.user.embedly_virtual_account_number or "").strip()
        rows = []
        if len("".join(c for c in account_number if c.isdigit())) == 10:
            try:
                effective_start = start_dt or timezone.make_aware(datetime(2020, 1, 1, 0, 0, 0))
                effective_end = end_dt or timezone.now()
                partner = EmbedlyClient().get_wallet_history_by_account(
                    account_number=account_number,
                    from_dt=effective_start,
                    to_dt=effective_end,
                    page_number=1,
                    page_size=100,
                )
                payload_rows = ((partner.get("data") or {}).get("walletHistories") or []) if isinstance(partner, dict) else []
                rows = _map_embedly_history_rows(payload_rows)
            except EmbedlyAPIError as e:
                rows = []
                logger.warning("Embedly wallet history failed for user_id=%s: %s", request.user.pk, e)
        if not rows:
            qs = WalletHistoryEvent.objects.filter(user=request.user).order_by("-created_at", "-id")
            if direction != "all":
                qs = qs.filter(direction=direction)
            if start_dt:
                qs = qs.filter(created_at__gte=start_dt)
            if end_dt:
                qs = qs.filter(created_at__lte=end_dt)
            qs = qs[:500]
            rows = _history_rows(qs)
        else:
            if direction != "all":
                rows = [r for r in rows if r.get("direction") == direction]
            if start_dt or end_dt:
                clipped = []
                for r in rows:
                    c = r.get("created_at")
                    if not c:
                        continue
                    try:
                        dt = datetime.fromisoformat(str(c).replace("Z", "+00:00"))
                        if timezone.is_naive(dt):
                            dt = timezone.make_aware(dt)
                    except ValueError:
                        continue
                    if start_dt and dt < start_dt:
                        continue
                    if end_dt and dt > end_dt:
                        continue
                    clipped.append(r)
                rows = clipped
        if (request.query_params.get("format") or "").strip().lower() == "csv":
            lines = ["date,direction,amount,currency,source,reference,note"]
            for r in rows:
                note = (r["note"] or "").replace('"', '""')
                lines.append(
                    f'{r["created_at"] or ""},{r["direction"]},{r["amount"]},{r["currency"]},'
                    f'{r["source"]},{r["reference"]},"{note}"'
                )
            content = "\n".join(lines)
            resp = HttpResponse(content, content_type="text/csv; charset=utf-8")
            resp["Content-Disposition"] = 'attachment; filename="wallet-history.csv"'
            return resp
        return Response({"count": len(rows), "results": rows})


class EmbedlyWalletOperatorHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        q = (request.query_params.get("q") or "").strip()
        account_number = "".join(c for c in str(request.query_params.get("account_number") or "") if c.isdigit())
        user_id_raw = (request.query_params.get("user_id") or "").strip()

        users_base_qs = User.objects.filter(embedly_wallet_id__isnull=False).exclude(embedly_wallet_id="")
        if q:
            users_base_qs = users_base_qs.filter(
                Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(username__icontains=q)
            )
        if account_number:
            users_base_qs = users_base_qs.filter(embedly_virtual_account_number__icontains=account_number)

        selected_user = None
        if user_id_raw:
            try:
                selected_user = users_base_qs.filter(pk=int(user_id_raw)).first()
            except ValueError:
                return Response({"detail": "user_id must be an integer."}, status=400)
        users_qs = users_base_qs.order_by("-id")[:100]
        if selected_user is None and users_qs:
            selected_user = users_qs[0]

        events_qs = WalletHistoryEvent.objects.none()
        history_rows = []
        if selected_user:
            account_number = (selected_user.embedly_virtual_account_number or "").strip()
            if len("".join(c for c in account_number if c.isdigit())) == 10:
                try:
                    partner = EmbedlyClient().get_wallet_history_by_account(
                        account_number=account_number,
                        from_dt=timezone.make_aware(datetime(2020, 1, 1, 0, 0, 0)),
                        to_dt=timezone.now(),
                        page_number=1,
                        page_size=100,
                    )
                    payload_rows = ((partner.get("data") or {}).get("walletHistories") or []) if isinstance(partner, dict) else []
                    history_rows = _map_embedly_history_rows(payload_rows)
                except EmbedlyAPIError:
                    history_rows = []
            if not history_rows:
                events_qs = WalletHistoryEvent.objects.filter(user=selected_user).order_by("-created_at", "-id")[:500]
                history_rows = _history_rows(events_qs)
        users_out = [
            {
                "id": u.id,
                "username": u.username,
                "first_name": u.first_name or "",
                "last_name": u.last_name or "",
                "account_number": u.embedly_virtual_account_number or "",
            }
            for u in users_qs
        ]
        return Response(
            {
                "users": users_out,
                "selected_user_id": selected_user.id if selected_user else None,
                "history": history_rows,
            }
        )


class EmbedlyWalletOperatorBanksView(APIView):
    """Cached Embedly bank list for operator payout UI (production payout host)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        q = (request.query_params.get("q") or "").strip().lower()
        banks = get_cached_banks_list()
        if q:
            banks = [
                b
                for b in banks
                if q in (b.get("bankname") or "").lower() or q in (b.get("bankcode") or "").lower()
            ][:200]
        return Response(
            {
                "banks": [
                    {"bank_code": b["bankcode"], "bank_name": b["bankname"]}
                    for b in banks
                ]
            }
        )


class EmbedlyWalletResolveAccountView(APIView):
    """Resolve a 10-digit destination account via parallel name enquiry (bounded probe set)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        acct = str(request.data.get("account_number") or "")
        result = resolve_destination_account(acct)
        if result.get("detail") and "exactly 10 digits" in str(result.get("detail")):
            return Response(result, status=400)
        return Response(result)


class EmbedlyWalletVerifyAccountView(APIView):
    """Name enquiry for a single selected bank (manual bank pick path)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        out = verify_destination_account(
            str(request.data.get("destination_bank_code") or ""),
            str(request.data.get("account_number") or ""),
        )
        if not out.get("ok"):
            return Response(out, status=400)
        return Response(out)


class EmbedlyWalletOperatorOrgWalletsView(APIView):
    """Embedly virtual accounts for operator **from** pickers (+ legacy hub metadata)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        q = (request.query_params.get("q") or "").strip()
        try:
            lim = int(request.query_params.get("limit", "80"))
        except (TypeError, ValueError):
            lim = 80
        wallets = list_organization_wallets_for_operator(search=q, limit=lim, exclude_hub=True)
        hub = _org_hub_account_digits()
        # Legacy app compatibility: older builds read these fields to decide if W2W may proceed.
        return Response(
            {
                "wallets": wallets,
                "hub_account_configured": len(hub) == 10,
                "hub_account_last4": hub[-4:] if len(hub) == 10 else None,
            }
        )


class EmbedlyWalletOperatorWalletToWalletView(APIView):
    """
    Embedly WaaS wallet-to-wallet (operator only).

    ``from_account`` is chosen from SuqSphere-registered org VAs (same as the operator list).
    ``to_account`` is the organization receive VA — entered by the admin per transfer.
    Legacy fallback: when old clients omit it, use ``EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER`` if configured.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        from_acct = "".join(c for c in str(request.data.get("from_account") or "") if c.isdigit())
        to_acct = "".join(
            c for c in str(request.data.get("to_account") or request.data.get("to_account_number") or "") if c.isdigit()
        )[:10]
        if len(to_acct) != 10:
            to_acct = _org_hub_account_digits()
        if len(to_acct) != 10:
            return Response(
                {
                    "detail": "to_account (10-digit receive wallet) is required, or configure "
                    "EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER for legacy clients."
                },
                status=400,
            )
        if len(from_acct) != 10:
            return Response({"detail": "from_account must be a 10-digit virtual account number."}, status=400)
        if from_acct == to_acct:
            return Response({"detail": "from_account and to_account must be different."}, status=400)
        if not user_for_org_virtual_account(from_acct):
            return Response({"detail": "from_account must be a SuqSphere organization (user) wallet."}, status=400)
        try:
            if request.data.get("amount") not in (None, ""):
                amount = int(request.data.get("amount"))
            else:
                amount = int(request.data.get("amount_naira"))
        except (TypeError, ValueError):
            return Response({"detail": "amount (integer naira) is required."}, status=400)
        if amount < 1:
            return Response({"detail": "amount must be at least 1 (₦1)."}, status=400)
        remarks = (request.data.get("remarks") or "Wallet transfer").strip()[:240]
        tx_ref = (request.data.get("transaction_reference") or "").strip()[:64]
        if not tx_ref:
            tx_ref = f"sq-w2w-{uuid.uuid4().hex[:20]}"
        body = {
            "fromAccount": from_acct,
            "toAccount": to_acct,
            "amount": amount,
            "transactionReference": tx_ref,
            "remarks": remarks,
        }
        try:
            raw = EmbedlyClient().wallet_to_wallet_transfer_v2(body)
        except EmbedlyAPIError as e:
            code = e.status_code or 502
            if code < 400:
                code = 502
            return Response(
                {"detail": str(e), "payload": e.payload if isinstance(e.payload, (dict, list)) else None},
                status=code,
            )
        logger.warning(
            "Embedly wallet-to-wallet: operator_id=%s from_last4=%s to_last4=%s amount=%s ref=%s",
            request.user.pk,
            from_acct[-4:],
            to_acct[-4:],
            amount,
            tx_ref,
        )
        return Response({"ok": True, "embedly": raw, "transaction_reference": tx_ref})


class EmbedlyWalletPayoutView(APIView):
    """
    Initiate Embedly inter-bank payout from a source virtual account.

    Organization debits: operator may supply ``source_account_number`` (10-digit VA).
    Legacy fallback: when omitted by older app builds, use ``EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER``.
    Alternatively pass ``target_user_id`` to debit that user's Embedly VA (no org secret).
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        wh = (getattr(settings, "EMBEDLY_PAYOUT_WEBHOOK_URL", None) or "").strip()
        if not wh:
            return Response(
                {"detail": "Set EMBEDLY_PAYOUT_WEBHOOK_URL on the server (Embedly payout webhook)."},
                status=503,
            )
        try:
            cid = EmbedlyClient().get_ngn_currency_id()
        except EmbedlyAPIError as e:
            return Response(
                {"detail": str(e), "payload": e.payload if isinstance(e.payload, (dict, list)) else None},
                status=e.status_code or 502,
            )
        target = None
        target_id = None
        target_id_raw = request.data.get("target_user_id")
        # Embedly docs specify "amount" as integer. Keep amount_kobo as backward-compatible fallback.
        amount_src = "amount"
        try:
            if request.data.get("amount") not in (None, ""):
                amount = int(request.data.get("amount"))
            else:
                amount = int(request.data.get("amount_kobo"))
                amount_src = "amount_kobo"
        except (TypeError, ValueError):
            return Response(
                {"detail": "amount must be an integer (fallback: amount_kobo)."},
                status=400,
            )
        if amount_src == "amount":
            if amount < 1:
                return Response({"detail": "amount must be at least 1 (₦1)."}, status=400)
            amount_for_embedly = amount
            amount_kobo = amount * 100
        else:
            if amount < 100:
                return Response({"detail": "amount_kobo must be at least 100 (₦1.00)."}, status=400)
            amount_for_embedly = amount
            amount_kobo = amount
        dest_bank = (request.data.get("destination_bank_code") or "").strip()
        dest_bank_name = (request.data.get("destination_bank_name") or "").strip()[:200]
        dest_acct = "".join(c for c in (request.data.get("destination_account_number") or "") if c.isdigit())
        dest_name = (request.data.get("destination_account_name") or "").strip()
        remarks = (request.data.get("remarks") or "Payout").strip()[:240]
        if not dest_bank or not dest_acct or not dest_name:
            return Response(
                {
                    "detail": "destination_bank_code, destination_account_number, and destination_account_name are required.",
                },
                status=400,
            )
        src_pick = request.data.get("source_account_number") or request.data.get("source_virtual_account_number")
        if src_pick in (None, ""):
            src_pick = _org_hub_account_digits()
        source_digits = "".join(c for c in str(src_pick or "") if c.isdigit()) if src_pick not in (None, "") else ""

        if len(source_digits) == 10:
            # Admin may type any valid organization debit VA here; do not require a local User mapping.
            owner = user_for_org_virtual_account(source_digits)
            src_num = source_digits
            if owner:
                target = owner
                target_id = int(owner.pk)
                ws = wallet_status_for_user(owner)
                va = ws.get("virtual_account") or {}
                src_name = (va.get("account_name") or "").strip()[:200]
                if not src_name:
                    src_name = (
                        f"{(owner.first_name or '').strip()} {(owner.last_name or '').strip()}".strip()[:200]
                        or (owner.username or "")[:200]
                    )
            else:
                # DB schema requires target_user_id not null; when source VA is org-only and
                # not mapped to a customer row, record this transfer under the operator user.
                target = request.user
                target_id = int(request.user.pk)
                src_name = (request.data.get("source_account_name") or "").strip()[:200]
                if not src_name:
                    src_name = (
                        (getattr(settings, "EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NAME", "") or "").strip()[:200]
                        or "SuqSphere Organization"
                    )
        elif source_digits:
            return Response({"detail": "source_account_number must be exactly 10 digits."}, status=400)
        elif target_id_raw not in (None, ""):
            try:
                target_id = int(target_id_raw)
            except (TypeError, ValueError):
                return Response({"detail": "target_user_id must be an integer."}, status=400)
            try:
                target = User.objects.get(pk=target_id)
            except User.DoesNotExist:
                return Response({"detail": "User not found."}, status=404)
            src_num = (target.embedly_virtual_account_number or "").strip()
            if not src_num:
                return Response({"detail": "Target user has no Embedly virtual account number."}, status=400)
            ws = wallet_status_for_user(target)
            va = ws.get("virtual_account") or {}
            src_name = (va.get("account_name") or "").strip()[:200]
            if not src_name:
                src_name = (
                    f"{(target.first_name or '').strip()} {(target.last_name or '').strip()}".strip()[:200]
                    or (target.username or "")[:200]
                )
        else:
            return Response(
                {
                    "detail": "Provide source_account_number (10-digit organization Embedly VA to debit), "
                    "configure EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER for legacy clients, "
                    "or pass target_user_id to debit that user's VA."
                },
                status=400,
            )
        cref = (request.data.get("customer_transaction_reference") or "").strip()
        if not cref:
            cref_anchor = str(target_id) if target_id is not None else f"src{(src_num or '')[-4:]}"
            cref = f"sq-{cref_anchor}-{uuid.uuid4().hex[:16]}"
        transfer = EmbedlyPayoutTransfer.objects.create(
            operator=request.user,
            target_user=target,
            amount_kobo=amount_kobo,
            destination_bank_code=dest_bank[:16],
            destination_bank_name=dest_bank_name,
            destination_account_number=dest_acct[:20],
            destination_account_name=dest_name[:200],
            source_virtual_account_number=src_num[:32],
            remarks=remarks,
            customer_transaction_reference=cref[:64],
            status=EmbedlyPayoutTransfer.Status.PENDING_INITIATE,
        )
        body = {
            "destinationBankCode": dest_bank[:16],
            "destinationAccountNumber": dest_acct[:20],
            "destinationAccountName": dest_name[:120],
            "sourceAccountNumber": src_num[:32],
            "sourceAccountName": src_name[:200],
            "remarks": remarks,
            "amount": amount_for_embedly,
            "currencyId": cid,
            "customerTransactionReference": cref[:64],
            "webhookUrl": wh[:500],
        }
        if bool(getattr(settings, "EMBEDLY_USE_STAGING", False)):
            st = str(getattr(settings, "EMBEDLY_PAYOUT_STAGING_STATUS", "") or "").strip().lower()
            if st in ("success", "failed"):
                body["stagingStatus"] = st
        payout_client = EmbedlyPayoutClient()
        logger.warning(
            "Embedly payout initiate: operator_id=%s target_user_id=%s transfer_id=%s "
            "payout_base=%s customer_ref=%s dest_bank=%s amount=%s src_last4=%s",
            request.user.pk,
            target_id,
            transfer.id,
            payout_client.base,
            cref,
            dest_bank[:16],
            amount_for_embedly,
            (src_num or "")[-4:],
        )
        try:
            raw = payout_client.inter_bank_transfer(body)
        except EmbedlyPayoutAPIError as e:
            logger.error(
                "Embedly payout failed: operator_id=%s transfer_id=%s http_status=%s detail=%r payload=%s",
                request.user.pk,
                transfer.id,
                getattr(e, "status_code", None),
                str(e),
                json.dumps(e.payload, default=str) if isinstance(e.payload, dict) else repr(e.payload),
            )
            transfer.status = EmbedlyPayoutTransfer.Status.FAILED
            transfer.error_message = str(e)[:2000]
            if isinstance(e.payload, dict):
                transfer.raw_initiate_response = e.payload
            transfer.save(
                update_fields=("status", "error_message", "raw_initiate_response", "updated_at")
            )
            return Response(
                {"detail": str(e), "payload": e.payload, "transfer_id": transfer.id},
                status=e.status_code or 502,
            )
        tx = (parse_initiate_transaction_reference(raw) or "")[:128]
        transfer.embedly_transaction_reference = tx
        transfer.raw_initiate_response = raw if isinstance(raw, dict) else {"data": raw}
        transfer.status = EmbedlyPayoutTransfer.Status.SUBMITTED
        transfer.save(
            update_fields=(
                "embedly_transaction_reference",
                "raw_initiate_response",
                "status",
                "updated_at",
            )
        )
        return Response(
            {
                "ok": True,
                "payout": raw,
                "customer_transaction_reference": cref,
                "embedly_transaction_reference": tx,
                "transfer_id": transfer.id,
                "transfer_status": transfer.status,
            }
        )


class EmbedlyWalletPayoutTransferStatusView(APIView):
    """Poll stored payout transfer status (webhook updates success/failed after initiate)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_can_embedly_wallet_payout(request.user):
            return Response({"detail": "Forbidden."}, status=403)
        tid = (request.query_params.get("transfer_id") or "").strip()
        if not tid:
            return Response({"detail": "transfer_id is required."}, status=400)
        try:
            pk = int(tid)
        except (TypeError, ValueError):
            return Response({"detail": "transfer_id must be an integer."}, status=400)
        t = EmbedlyPayoutTransfer.objects.filter(pk=pk, operator_id=request.user.pk).first()
        if not t:
            return Response({"detail": "Not found."}, status=404)
        out = {
            "transfer_id": t.id,
            "status": t.status,
            "webhook_received_at": t.webhook_received_at.isoformat() if t.webhook_received_at else None,
            "updated_at": t.updated_at.isoformat() if t.updated_at else None,
        }
        if t.status == EmbedlyPayoutTransfer.Status.FAILED and (t.error_message or "").strip():
            out["error_message"] = (t.error_message or "")[:500]
        return Response(out)


class EmbedlyPayoutWebhookView(APIView):
    """Embedly payout webhook: verify ``x-embedly-signature`` (sha512 HMAC of raw body) and update stored transfers."""

    permission_classes = [AllowAny]

    def post(self, request):
        raw = request.body or b""
        sig = request.headers.get("x-embedly-signature") or request.META.get("HTTP_X_EMBEDLY_SIGNATURE")
        verify = getattr(settings, "EMBEDLY_PAYOUT_WEBHOOK_VERIFY", True)
        if verify and not _verify_embedly_webhook_signature(raw, sig):
            return Response({"detail": "Invalid signature"}, status=401)
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            return Response({"detail": "Invalid JSON"}, status=400)

        event = str(payload.get("event") or "").lower()
        if event != "payout":
            return Response({"received": True})

        data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
        pref = str(
            data.get("paymentReference")
            or data.get("payment_reference")
            or data.get("transactionReference")
            or data.get("transactionRef")
            or ""
        ).strip()
        if not pref:
            return Response({"received": True})

        obj = (
            EmbedlyPayoutTransfer.objects.filter(embedly_transaction_reference=pref).first()
            or EmbedlyPayoutTransfer.objects.filter(customer_transaction_reference=pref).first()
        )
        now = timezone.now()
        status_raw = str(data.get("status") or "").lower()
        ok = "success" in status_raw or status_raw in ("completed", "complete")
        bad = any(x in status_raw for x in ("fail", "declin", "error", "reject", "revers")) and not ok

        if obj:
            obj.raw_webhook_payload = payload
            obj.webhook_received_at = now
            update_fields = ["raw_webhook_payload", "webhook_received_at", "status", "updated_at"]
            if ok:
                obj.status = EmbedlyPayoutTransfer.Status.SUCCESS
                WalletHistoryEvent.objects.get_or_create(
                    user=obj.target_user,
                    direction=WalletHistoryEvent.Direction.DEBIT,
                    reference=(obj.embedly_transaction_reference or obj.customer_transaction_reference or "")[:128],
                    source="operator_interbank_payout",
                    defaults={
                        "amount": (Decimal(obj.amount_kobo or 0) / Decimal("100")).quantize(Decimal("0.01")),
                        "currency": "NGN",
                        "note": "Operator interbank payout",
                        "metadata": {
                            "transfer_id": obj.id,
                            "destination_bank_code": obj.destination_bank_code,
                            "destination_account_number": obj.destination_account_number,
                        },
                    },
                )
            elif bad:
                obj.status = EmbedlyPayoutTransfer.Status.FAILED
                fail_msg = (
                    data.get("message")
                    or data.get("Message")
                    or data.get("reason")
                    or data.get("failureReason")
                    or ""
                )
                if fail_msg:
                    obj.error_message = str(fail_msg)[:2000]
                    update_fields.append("error_message")
            obj.save(update_fields=tuple(update_fields))

        return Response({"received": True})
