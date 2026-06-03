"""
Provision Embedly individual customers + NGN wallets (virtual accounts) for SuqSphere users.
"""
from __future__ import annotations

import logging
import re
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.core.mail import send_mail

from network.embedly_client import EmbedlyAPIError, EmbedlyClient
from network.models import NIGERIAN_STATES, User, WalletHistoryEvent

logger = logging.getLogger(__name__)


def _to_decimal_amount(value: Any) -> Optional[Decimal]:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _wallet_display_name(user) -> str:
    s = f"{(user.first_name or '').strip()} {(user.last_name or '').strip()}".strip()
    return s or (user.username or f"user{user.pk}")


def _notify_wallet_credit_if_needed(user, available_balance: Any) -> None:
    """
    Send one email when available balance increases.
    Baseline is stored on User to avoid duplicate alerts across refresh polls.
    """
    curr = _to_decimal_amount(available_balance)
    if curr is None:
        return

    prev = getattr(user, "embedly_last_available_balance", None)
    prev_dec = _to_decimal_amount(prev)

    # First seen balance: set baseline, don't alert.
    if prev_dec is None:
        type(user).objects.filter(pk=user.pk).update(embedly_last_available_balance=curr)
        return

    if curr == prev_dec:
        return

    updates: dict[str, Any] = {"embedly_last_available_balance": curr}
    credit_delta = curr - prev_dec
    if credit_delta > 0:
        WalletHistoryEvent.objects.create(
            user=user,
            direction=WalletHistoryEvent.Direction.CREDIT,
            amount=credit_delta.quantize(Decimal("0.01")),
            currency="NGN",
            source="wallet_balance_refresh",
            reference="",
            note="Wallet credited",
            metadata={"previous_available": str(prev_dec), "current_available": str(curr)},
        )
        recipients = list(getattr(settings, "EMBEDLY_WALLET_CREDIT_ALERT_EMAILS", []) or [])
        if recipients:
            subject = "Wallet credit alert"
            body = (
                "A wallet has been credited.\n\n"
                f"User: {_wallet_display_name(user)}\n"
                f"Username: {user.username}\n"
                f"User ID: {user.pk}\n"
                f"Credited amount: ₦{credit_delta:,.2f}\n"
                f"New available balance: ₦{curr:,.2f}\n"
                f"Account number: {(user.embedly_virtual_account_number or '').strip() or 'N/A'}\n"
            )
            try:
                send_mail(
                    subject=subject,
                    message=body,
                    from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
                    recipient_list=recipients,
                    fail_silently=False,
                )
                updates["embedly_last_credit_notified_at"] = timezone.now()
            except Exception:
                logger.exception("Wallet credit alert email failed for user %s", user.pk)

    type(user).objects.filter(pk=user.pk).update(**updates)


def nigerian_states_for_api() -> list[dict[str, str]]:
    """Codes + labels for wallet KYC (matches ``User.state`` choices)."""
    return [{"code": code, "label": label} for code, label in NIGERIAN_STATES]


def _normalize_nigerian_state(raw: str) -> tuple[Optional[str], Optional[str]]:
    """
    Returns (canonical_code, region_label_for_embedly) or (None, None).
    Embedly/BVN records often use e.g. "Ogun State"; we send city as "LGA, Ogun State".
    """
    s = (raw or "").strip()
    if not s:
        return None, None
    su = s.upper().replace("  ", " ")
    for code, label in NIGERIAN_STATES:
        if su == code.upper() or su == label.upper():
            if code == "FCT":
                return code, label
            return code, f"{label} State"
    # e.g. user pasted "Ogun State"
    for code, label in NIGERIAN_STATES:
        if code == "FCT":
            continue
        full = f"{label} State"
        if su == full.upper():
            return code, full
    return None, None


def _normalize_dob_for_embedly(raw: str) -> str:
    """
    Embedly / BVN expect ``YYYY-MM-DDT00:00:00`` (no timezone), matching typical WaaS payloads.
    """
    s = (raw or "").strip()
    if not s:
        raise EmbedlyAPIError("dob is required", status_code=400)
    if "T" in s:
        date_part = s.split("T", 1)[0].strip()
    elif " " in s:
        date_part = s.split(" ", 1)[0].strip()
    else:
        date_part = s[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_part):
        raise EmbedlyAPIError(
            "Date of birth must be YYYY-MM-DD (must match your BVN record).",
            status_code=400,
        )
    y, mo, d = date_part.split("-")
    try:
        yi, mi, di = int(y), int(mo), int(d)
        if not (1 <= mi <= 12 and 1 <= di <= 31):
            raise ValueError
    except ValueError as e:
        raise EmbedlyAPIError(
            "Date of birth is not a valid calendar date.",
            status_code=400,
        ) from e
    return f"{yi:04d}-{mi:02d}-{di:02d}T00:00:00"


def embedly_configured() -> bool:
    return bool(
        (getattr(settings, "EMBEDLY_API_KEY", "") or "").strip()
        and (getattr(settings, "EMBEDLY_ORGANIZATION_ID", "") or "").strip()
    )


def _normalize_ng_mobile(raw: Optional[str]) -> str:
    if not raw:
        return ""
    s = re.sub(r"\s+", "", str(raw).strip())
    if s.startswith("+234"):
        s = "0" + s[4:]
    elif s.startswith("234") and len(s) >= 13:
        s = "0" + s[3:]
    if s.startswith("0") and len(s) >= 10:
        return s[:11] if len(s) >= 11 else s
    if s.isdigit() and len(s) == 10:
        return "0" + s
    return s


def _looks_like_ng_mobile_11(s: str) -> bool:
    return bool(s) and bool(re.match(r"^0\d{10}$", s))


def _email_valid_for_embedly(email: str) -> bool:
    e = (email or "").strip()
    if not e or "@" not in e:
        return False
    local, _, domain = e.partition("@")
    if len(local) < 1 or len(domain) < 3 or "." not in domain:
        return False
    return True


def _synthetic_staging_email(user) -> str:
    # RFC 2606 .invalid — unique per user for staging Embedly customers
    return f"embedly-staging-u{user.pk}@suqsphere.invalid"


def _synthetic_staging_mobile(user) -> str:
    # 11 digits, 080 + 8 digits derived from user id (unique in normal DB ranges)
    n = (user.pk * 1_622_629_987) % 100_000_000
    if n < 1_000_000:
        n += 1_000_000
    return f"080{n:08d}"


def _resolve_contact_for_embedly(user) -> tuple[str, str, bool]:
    """
    Returns (email, mobile, used_synthetic).
    With EMBEDLY_SYNTHETIC_CONTACT_FALLBACK (default on staging), fills missing email
    or missing/invalid Nigerian mobile with deterministic sample values.
    """
    allow = bool(getattr(settings, "EMBEDLY_SYNTHETIC_CONTACT_FALLBACK", False))
    email = (user.email or "").strip()
    if not _email_valid_for_embedly(email):
        email = ""
    used = False
    if not email:
        if not allow:
            raise EmbedlyAPIError(
                "User has no email; set one or enable staging synthetic contact fallback",
                status_code=400,
            )
        email = _synthetic_staging_email(user)
        used = True

    raw_phone = getattr(user, "phone_number", None)
    mobile = _normalize_ng_mobile(raw_phone) if raw_phone else ""
    if not _looks_like_ng_mobile_11(mobile):
        if not allow:
            raise EmbedlyAPIError(
                "User needs a valid Nigerian mobile (11 digits, 0…) or enable "
                "EMBEDLY_SYNTHETIC_CONTACT_FALLBACK for staging sample numbers",
                status_code=400,
            )
        mobile = _synthetic_staging_mobile(user)
        used = True

    return email[:120], mobile, used


def _user_display_name(user) -> str:
    parts = [user.first_name or "", user.last_name or ""]
    name = " ".join(p for p in parts if p).strip()
    if name:
        return name[:120]
    return (user.username or f"user{user.pk}")[:120]


# App wallet: core identity + next of kin must come from the client. Production Embedly rejects
# mirrored defaults (e.g. next of kin using the same phone as the applicant).
KYC_REQUIRED_PERSONAL_FIELDS = (
    "firstName",
    "lastName",
    "dob",
    "emailAddress",
    "mobileNumber",
    "state",
    "city",
    "address",
)
KYC_REQUIRED_NEXT_OF_KIN_FIELDS = (
    "nextOfKin_surname",
    "nextOfKin_firstName",
    "nextOfKin_otherNames",
    "nextOfKin_relationship",
    "nextOfKin_mobileNumber",
    "nextOfKin_address",
)


def _strip_or_empty(v: Any) -> str:
    if v is None:
        return ""
    return str(v).strip()


def _default_passport_url() -> str:
    u = (getattr(settings, "EMBEDLY_PASSPORT_PLACEHOLDER_URL", "") or "").strip()
    if u:
        return u[:500]
    home = (getattr(settings, "FRONTEND_URL", "https://suqsphere.com") or "").rstrip("/")
    return f"{home}/static/landing/favicon.png"[:500]


def normalize_and_validate_kyc(kyc: Any) -> dict[str, Any]:
    if not isinstance(kyc, dict):
        raise EmbedlyAPIError("KYC must be a JSON object", status_code=400)
    nk_in = kyc.get("nextOfKin")
    if isinstance(nk_in, dict):
        kyc = dict(kyc)
        flat_pairs = (
            ("nextOfKin_surname", nk_in.get("surname")),
            ("nextOfKin_firstName", nk_in.get("firstName")),
            ("nextOfKin_otherNames", nk_in.get("otherNames")),
            ("nextOfKin_relationship", nk_in.get("relationship")),
            ("nextOfKin_mobileNumber", nk_in.get("mobileNumber")),
            ("nextOfKin_address", nk_in.get("address")),
        )
        for fk, val in flat_pairs:
            if val is not None and str(val).strip() and not _strip_or_empty(kyc.get(fk)):
                kyc[fk] = val
    out: dict[str, Any] = {}
    for key in KYC_REQUIRED_PERSONAL_FIELDS:
        val = _strip_or_empty(kyc.get(key))
        if not val:
            raise EmbedlyAPIError(f"KYC field '{key}' is required", status_code=400)
        out[key] = val

    st_code, st_label = _normalize_nigerian_state(out["state"])
    if not st_code or not st_label:
        raise EmbedlyAPIError(
            "state must be one of the Nigerian states in the app list.",
            status_code=400,
        )
    out["state_code"] = st_code
    out["state_embedly_label"] = st_label
    city_town = _strip_or_empty(out["city"])[:60]
    out["city_for_embedly"] = f"{city_town}, {st_label}"[:80]

    out["dob"] = _normalize_dob_for_embedly(out["dob"])

    if not _email_valid_for_embedly(out["emailAddress"]):
        raise EmbedlyAPIError("Invalid emailAddress", status_code=400)
    mob = _normalize_ng_mobile(out["mobileNumber"])
    if not _looks_like_ng_mobile_11(mob):
        raise EmbedlyAPIError("mobileNumber must be a valid Nigerian mobile (11 digits, 0…)", status_code=400)
    out["mobileNumber_normalized"] = mob
    bvn = re.sub(r"\D", "", str(kyc.get("bvn", "")))
    if len(bvn) != 11:
        raise EmbedlyAPIError("BVN must be exactly 11 digits", status_code=400)
    out["bvn"] = bvn

    pep_raw = kyc.get("pepDeclaration", False)
    if isinstance(pep_raw, bool):
        out["pepDeclaration"] = pep_raw
    else:
        s = str(pep_raw).strip().lower()
        if s in ("true", "1", "yes"):
            out["pepDeclaration"] = True
        elif s in ("false", "0", "no", ""):
            out["pepDeclaration"] = False
        else:
            raise EmbedlyAPIError("pepDeclaration must be true or false", status_code=400)

    mid = _strip_or_empty(kyc.get("middleName")) or "NMN"
    out["middleName"] = mid[:80]
    out["gender"] = (_strip_or_empty(kyc.get("gender")) or "Male")[:20]
    out["maritalStatus"] = (_strip_or_empty(kyc.get("maritalStatus")) or "Single")[:40]
    out["employmentStatus"] = (_strip_or_empty(kyc.get("employmentStatus")) or "Employed")[:60]
    out["occupation"] = (_strip_or_empty(kyc.get("occupation")) or "Not specified")[:80]
    out["sourceOfFunds"] = (_strip_or_empty(kyc.get("sourceOfFunds")) or "MonthlySalary")[:80]
    pu = _strip_or_empty(kyc.get("passportUrl"))
    out["passportUrl"] = (pu or _default_passport_url())[:500]
    out["mothersMaidenName"] = (_strip_or_empty(kyc.get("mothersMaidenName")) or "NA")[:120]

    for nk_key in KYC_REQUIRED_NEXT_OF_KIN_FIELDS:
        nk_val = _strip_or_empty(kyc.get(nk_key))
        if not nk_val:
            raise EmbedlyAPIError(f"KYC field '{nk_key}' is required (next of kin)", status_code=400)
        out[nk_key] = nk_val
    out["nextOfKin_surname"] = out["nextOfKin_surname"][:80]
    out["nextOfKin_firstName"] = out["nextOfKin_firstName"][:80]
    out["nextOfKin_otherNames"] = out["nextOfKin_otherNames"][:120]
    out["nextOfKin_relationship"] = out["nextOfKin_relationship"][:60]
    nk_mob = _normalize_ng_mobile(out["nextOfKin_mobileNumber"])
    if not _looks_like_ng_mobile_11(nk_mob):
        raise EmbedlyAPIError(
            "nextOfKin_mobileNumber must be a valid Nigerian mobile (11 digits, 0…)",
            status_code=400,
        )
    if nk_mob == out["mobileNumber_normalized"]:
        raise EmbedlyAPIError(
            "Next of kin mobile number must be different from your own mobile number.",
            status_code=400,
        )
    out["nextOfKin_mobileNumber_normalized"] = nk_mob
    out["nextOfKin_address"] = out["nextOfKin_address"][:250]

    try:
        tier = int(kyc.get("customerTierId", 0))
    except (TypeError, ValueError):
        tier = 0
    out["customerTierId"] = tier
    return out


def _build_individual_customer_body_from_kyc(user, client: EmbedlyClient, k: dict[str, Any]) -> dict[str, Any]:
    org = client.organization_id
    if not org:
        raise EmbedlyAPIError("EMBEDLY_ORGANIZATION_ID is not set", status_code=500)
    mobile = k["mobileNumber_normalized"]
    addr = k["address"][:250]
    return {
        "organizationId": org,
        "firstName": k["firstName"][:80],
        "middleName": k["middleName"][:80],
        "lastName": k["lastName"][:80],
        "dob": k["dob"][:32],
        "customerTypeId": client.get_individual_customer_type_id(),
        "customerTierId": int(k["customerTierId"]),
        "alias": (user.username or str(user.pk))[:64],
        "countryId": client.get_nigeria_country_id(),
        "city": (k.get("city_for_embedly") or k["city"])[:80],
        "address": addr,
        "mobileNumber": mobile,
        "emailAddress": k["emailAddress"][:120],
        "gender": k["gender"][:20],
        "maritalStatus": k["maritalStatus"][:40],
        "pepDeclaration": bool(k["pepDeclaration"]),
        "employmentStatus": k["employmentStatus"][:60],
        "occupation": k["occupation"][:80],
        "sourceOfFunds": k["sourceOfFunds"][:80],
        "passportUrl": k["passportUrl"][:500],
        "mothersMaidenName": k["mothersMaidenName"][:120],
        "nextOfKin": {
            "surname": k["nextOfKin_surname"][:80],
            "firstName": k["nextOfKin_firstName"][:80],
            "otherNames": k["nextOfKin_otherNames"][:120],
            "relationship": k["nextOfKin_relationship"][:60],
            "mobileNumber": k["nextOfKin_mobileNumber_normalized"],
            "address": k["nextOfKin_address"][:250],
        },
    }


def _build_customer_payload(
    user,
    client: EmbedlyClient,
    *,
    email: str,
    mobile: str,
    customer_profile: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    org = client.organization_id
    if not org:
        raise EmbedlyAPIError("EMBEDLY_ORGANIZATION_ID is not set", status_code=500)
    cp = customer_profile or {}
    city = (_strip_or_empty(cp.get("city")) or (getattr(user, "state", None) or "Lagos")) or "Lagos"
    address = _strip_or_empty(cp.get("address")) or f"{city}, {(user.country or 'Nigeria')}"
    dob = _normalize_dob_for_embedly(
        (_strip_or_empty(cp.get("dob")) or (getattr(settings, "EMBEDLY_DEFAULT_DOB", None) or "1990-01-15")).strip()
    )
    fname = (user.first_name or user.username or "User")[:80]
    lname = (user.last_name or "SuqSphere")[:80]
    return {
        "organizationId": org,
        "firstName": fname,
        "middleName": (_strip_or_empty(cp.get("middleName")) or "NMN")[:80],
        "lastName": lname,
        "dob": dob,
        "customerTypeId": client.get_individual_customer_type_id(),
        "alias": (user.username or str(user.pk))[:64],
        "countryId": client.get_nigeria_country_id(),
        "city": str(city)[:80],
        "address": address[:250],
        "mobileNumber": mobile,
        "emailAddress": email[:120],
    }


def _create_or_sync_wallet(
    client: EmbedlyClient,
    u,
    currency_id: str,
    display: str,
    *,
    production_bvn: Optional[str] = None,
) -> dict[str, Any]:
    """Create NGN wallet or, if Embedly already has one, sync the first/default wallet row."""
    if client.use_staging:
        _staging_submit_bvn_if_configured(client, u.embedly_customer_id)
    elif production_bvn:
        bvn = re.sub(r"\D", "", production_bvn)
        if len(bvn) == 11:
            try:
                client.submit_premium_kyc_bvn(u.embedly_customer_id, bvn)
            except EmbedlyAPIError as e:
                msg = str(e).lower()
                if "already" not in msg and "completed" not in msg and "verified" not in msg:
                    raise
    try:
        return client.create_wallet(u.embedly_customer_id, currency_id, name=display)
    except EmbedlyAPIError as e:
        if "allowed number of wallets" not in str(e).lower():
            raise
    rows = client.list_wallets_for_customer(u.embedly_customer_id)
    if not rows:
        raise EmbedlyAPIError(
            "Embedly reported max wallets but returned no wallets for this customer",
            payload=None,
        ) from e
    pick = next((r for r in rows if r.get("isDefault")), rows[0])
    va = pick.get("virtualAccount") or {}
    return {
        "walletId": str(pick.get("id")),
        "virtualAccount": va,
        "message": "synced_existing_wallet",
    }


def _staging_submit_bvn_if_configured(client: EmbedlyClient, customer_id: str) -> None:
    """Embedly staging typically requires BVN KYC before wallet creation."""
    if not client.use_staging:
        return
    if not getattr(settings, "EMBEDLY_STAGING_AUTO_BVN", True):
        return
    pool = list(getattr(settings, "EMBEDLY_STAGING_BVN_POOL", None) or [])
    single = (getattr(settings, "EMBEDLY_STAGING_BVN_VALUE", None) or "").strip()
    if single and single not in pool:
        pool.insert(0, single)
    if not pool:
        return
    last_err: Optional[EmbedlyAPIError] = None
    for bvn in pool:
        try:
            client.submit_premium_kyc_bvn(customer_id, bvn)
            return
        except EmbedlyAPIError as e:
            msg = str(e).lower()
            if "already completed" in msg or "already been verified" in msg:
                return
            if "invalid" in msg and "bvn" in msg:
                last_err = e
                continue
            raise
    if last_err:
        raise last_err


def _provision_embedly_wallet_legacy(
    user, *, customer_profile: Optional[dict[str, Any]] = None
) -> dict[str, Any]:
    """CLI / staging ops: create customer + wallet from Django profile (synthetic contact allowed on staging)."""
    if not embedly_configured():
        raise EmbedlyAPIError(
            "Embedly is not configured (set EMBEDLY_API_KEY and EMBEDLY_ORGANIZATION_ID)",
            status_code=503,
        )
    client = EmbedlyClient()
    result: dict[str, Any] = {
        "customer_id": None,
        "wallet_id": None,
        "virtual_account": None,
        "staging_synthetic_contact": False,
    }

    with transaction.atomic():
        u = type(user).objects.select_for_update().get(pk=user.pk)
        currency_id = client.get_ngn_currency_id()
        display = (u.username or f"user{u.pk}")[:120]
        email, mobile, synth_contact = _resolve_contact_for_embedly(u)
        result["staging_synthetic_contact"] = synth_contact
        u.embedly_registered_email = email[:120]
        u.embedly_registered_phone = mobile[:20]

        if not u.embedly_customer_id:
            linked = client.find_customer_id_by_email(email)
            if linked:
                u.embedly_customer_id = linked
                u.embedly_last_error = ""
                u.save(
                    update_fields=[
                        "embedly_customer_id",
                        "embedly_last_error",
                        "embedly_registered_email",
                        "embedly_registered_phone",
                    ]
                )
                result["customer_id"] = linked
            else:
                payload = _build_customer_payload(
                    u,
                    client,
                    email=email,
                    mobile=mobile,
                    customer_profile=customer_profile,
                )
                cust = client.create_individual_customer_v2(payload)
                cid = str(cust["id"])
                u.embedly_customer_id = cid
                u.embedly_last_error = ""
                u.save(
                    update_fields=[
                        "embedly_customer_id",
                        "embedly_last_error",
                        "embedly_registered_email",
                        "embedly_registered_phone",
                    ]
                )
                result["customer_id"] = cid
        else:
            result["customer_id"] = u.embedly_customer_id

        if u.embedly_wallet_id:
            result["wallet_id"] = u.embedly_wallet_id
            result["virtual_account"] = {
                "account_number": u.embedly_virtual_account_number,
                "bank_code": u.embedly_virtual_bank_code,
                "bank_name": u.embedly_virtual_bank_name,
            }
            u.embedly_last_error = ""
            u.save(
                update_fields=[
                    "embedly_last_error",
                    "embedly_registered_email",
                    "embedly_registered_phone",
                ]
            )
            return result

        widata = _create_or_sync_wallet(client, u, currency_id, display, production_bvn=None)
        va = widata.get("virtualAccount") or {}
        u.embedly_wallet_id = str(widata["walletId"])
        u.embedly_currency_id = currency_id
        u.embedly_virtual_account_number = str(va.get("accountNumber") or "")[:32] or None
        u.embedly_virtual_bank_code = str(va.get("bankCode") or "")[:16] or None
        u.embedly_virtual_bank_name = str(va.get("bankName") or "")[:128] or None
        u.embedly_wallet_provisioned_at = timezone.now()
        u.embedly_last_error = ""
        u.save(
            update_fields=[
                "embedly_wallet_id",
                "embedly_currency_id",
                "embedly_virtual_account_number",
                "embedly_virtual_bank_code",
                "embedly_virtual_bank_name",
                "embedly_wallet_provisioned_at",
                "embedly_last_error",
                "embedly_registered_email",
                "embedly_registered_phone",
            ]
        )
        result["wallet_id"] = u.embedly_wallet_id
        result["virtual_account"] = {
            "account_number": u.embedly_virtual_account_number,
            "bank_code": u.embedly_virtual_bank_code,
            "bank_name": u.embedly_virtual_bank_name,
        }
    return result


def _embedly_customer_row_matches_kyc_names(row: Optional[dict[str, Any]], nk: dict[str, Any]) -> bool:
    """Compare partner list row to app KYC (case-insensitive)."""
    if not row or not isinstance(row, dict):
        return False
    rfn = (row.get("firstName") or "").strip().casefold()
    rln = (row.get("lastName") or "").strip().casefold()
    kfn = (nk.get("firstName") or "").strip().casefold()
    kln = (nk.get("lastName") or "").strip().casefold()
    return bool(kfn and kln and rfn == kfn and rln == kln)


def _provision_embedly_wallet_from_app_kyc(user, kyc: dict[str, Any]) -> dict[str, Any]:
    """Mobile app path: user accepted terms + full KYC payload.

    Embedly creates customers on their side before wallet creation (BVN is bound to ``customerId``).
    If wallet or BVN fails after ``create_individual_customer_v2``, Embedly may still keep that
    customer; Django cannot roll that back. We therefore:

    - Clear a stale ``embedly_customer_id`` in a separate DB update *before* the main atomic block,
      so that clear is not lost if the later wallet step fails and rolls back.
    - Persist ``embedly_customer_id`` together with wallet fields in a single save after BVN + wallet
      succeed, so local DB never shows a new customer id without a wallet from this flow.
    """
    if not embedly_configured():
        raise EmbedlyAPIError(
            "Embedly is not configured (set EMBEDLY_API_KEY and EMBEDLY_ORGANIZATION_ID)",
            status_code=503,
        )
    if not getattr(user, "embedly_wallet_terms_accepted_at", None):
        raise EmbedlyAPIError(
            "Accept the wallet terms and consent in the app before creating a wallet.",
            status_code=403,
        )
    nk = normalize_and_validate_kyc(kyc)
    client = EmbedlyClient()
    result: dict[str, Any] = {
        "customer_id": None,
        "wallet_id": None,
        "virtual_account": None,
        "staging_synthetic_contact": False,
    }

    u_precheck = (
        type(user)
        .objects.only("pk", "embedly_customer_id", "embedly_wallet_id")
        .get(pk=user.pk)
    )
    if u_precheck.embedly_customer_id and not u_precheck.embedly_wallet_id:
        existing_row = client.find_customer_row_by_id(str(u_precheck.embedly_customer_id))
        if existing_row and not _embedly_customer_row_matches_kyc_names(existing_row, nk):
            type(user).objects.filter(pk=user.pk).update(
                embedly_customer_id=None,
                embedly_last_error="",
            )

    with transaction.atomic():
        u = type(user).objects.select_for_update().get(pk=user.pk)
        if not u.embedly_wallet_terms_accepted_at:
            raise EmbedlyAPIError(
                "Accept the wallet terms and consent in the app before creating a wallet.",
                status_code=403,
            )
        currency_id = client.get_ngn_currency_id()
        display = _user_display_name(u)
        email = nk["emailAddress"][:120]
        mobile = nk["mobileNumber_normalized"]
        u.embedly_registered_email = email
        u.embedly_registered_phone = mobile[:20]

        if u.embedly_wallet_id:
            result["customer_id"] = u.embedly_customer_id
            result["wallet_id"] = u.embedly_wallet_id
            result["virtual_account"] = {
                "account_number": u.embedly_virtual_account_number,
                "bank_code": u.embedly_virtual_bank_code,
                "bank_name": u.embedly_virtual_bank_name,
            }
            u.embedly_last_error = ""
            u.save(
                update_fields=[
                    "embedly_last_error",
                    "embedly_registered_email",
                    "embedly_registered_phone",
                ]
            )
            return result

        db_cid = (str(u.embedly_customer_id).strip() if u.embedly_customer_id else "")
        if db_cid:
            partner_cid = db_cid
        else:
            row = client.find_customer_row_by_email(email.lower())
            if row and _embedly_customer_row_matches_kyc_names(row, nk):
                partner_cid = str(row.get("id") or "")
                if not partner_cid:
                    raise EmbedlyAPIError(
                        "Embedly returned a customer for this email without an id. Contact support.",
                        status_code=502,
                    )
            elif row:
                cid_conflict = str(row.get("id") or "")
                if not cid_conflict:
                    raise EmbedlyAPIError(
                        "Embedly returned a customer for this email without an id. Contact support.",
                        status_code=502,
                    )
                try:
                    client.patch_update_customer_name_v1(cid_conflict, nk)
                except EmbedlyAPIError as e:
                    raise EmbedlyAPIError(
                        "This email is already registered on Embedly under different profile details, "
                        "and the partner did not allow updating them to match your KYC. "
                        "Try the same first and last name as that registration, use another email, "
                        "or contact Embedly support if the old profile should be removed.",
                        status_code=400,
                        payload=e.payload,
                    ) from e
                partner_cid = cid_conflict
            else:
                payload = _build_individual_customer_body_from_kyc(u, client, nk)
                cust = client.create_individual_customer_v2(payload)
                partner_cid = str(cust.get("id") or "")
                if not partner_cid:
                    raise EmbedlyAPIError(
                        "Embedly customer create returned no id.",
                        status_code=502,
                        payload=cust,
                    )

        u.embedly_customer_id = partner_cid

        prod_bvn = None if client.use_staging else nk["bvn"]
        widata = _create_or_sync_wallet(
            client, u, currency_id, display, production_bvn=prod_bvn
        )
        va = widata.get("virtualAccount") or {}
        u.embedly_customer_id = partner_cid
        u.embedly_wallet_id = str(widata["walletId"])
        u.embedly_currency_id = currency_id
        u.embedly_virtual_account_number = str(va.get("accountNumber") or "")[:32] or None
        u.embedly_virtual_bank_code = str(va.get("bankCode") or "")[:16] or None
        u.embedly_virtual_bank_name = str(va.get("bankName") or "")[:128] or None
        u.embedly_wallet_provisioned_at = timezone.now()
        u.embedly_last_error = ""
        u.save(
            update_fields=[
                "embedly_customer_id",
                "embedly_wallet_id",
                "embedly_currency_id",
                "embedly_virtual_account_number",
                "embedly_virtual_bank_code",
                "embedly_virtual_bank_name",
                "embedly_wallet_provisioned_at",
                "embedly_last_error",
                "embedly_registered_email",
                "embedly_registered_phone",
            ]
        )
        result["customer_id"] = partner_cid
        result["wallet_id"] = u.embedly_wallet_id
        result["virtual_account"] = {
            "account_number": u.embedly_virtual_account_number,
            "bank_code": u.embedly_virtual_bank_code,
            "bank_name": u.embedly_virtual_bank_name,
        }
    return result


def provision_embedly_wallet(
    user,
    kyc: Optional[dict[str, Any]] = None,
    customer_profile: Optional[dict[str, Any]] = None,
    *,
    bypass_terms_and_kyc_for_cli: bool = False,
) -> dict[str, Any]:
    """
    Create Embedly customer (v2) and NGN wallet if missing.

    Mobile app: pass full ``kyc`` dict and ensure the user has accepted wallet terms (see API).
    Management command: pass ``bypass_terms_and_kyc_for_cli=True`` for legacy profile-based provisioning.
    """
    # Wallet creation is now simplified: derive required customer fields from user profile.
    # Keep both paths mapped to the same minimal customer+wallet flow.
    _ = kyc  # backward compatibility for callers still sending legacy payloads.
    if bypass_terms_and_kyc_for_cli:
        return _provision_embedly_wallet_legacy(user, customer_profile=customer_profile)
    return _provision_embedly_wallet_legacy(user, customer_profile=customer_profile)


def _format_transfer_account_title(prefix: str, embedly_individual_name: Optional[str]) -> str:
    """
    Bank apps often show "{merchant} / {customer legal name}".
    If Embedly already returns a string containing " / ", use it as-is.
    """
    p = (prefix or "").strip() or "SuqSphere LTD"
    n = (embedly_individual_name or "").strip()
    if not n:
        return f"{p} / —"
    if " / " in n:
        return n[:300]
    n_low = n.casefold()
    p_low = p.casefold()
    if n_low == p_low or n_low.startswith(f"{p_low} /"):
        return n[:300]
    return f"{p} / {n}"[:300]


def _person_name_from_customer_row(row: Any) -> Optional[str]:
    if not isinstance(row, dict):
        return None
    fn = (row.get("firstName") or "").strip() if isinstance(row.get("firstName"), str) else ""
    mid = (row.get("middleName") or "").strip() if isinstance(row.get("middleName"), str) else ""
    if mid.upper() == "NMN":
        mid = ""
    ln = (row.get("lastName") or "").strip() if isinstance(row.get("lastName"), str) else ""
    parts = " ".join(x for x in (fn, mid, ln) if x).strip()
    return parts[:200] if parts else None


def _person_name_from_wallet_row(w: Any) -> Optional[str]:
    if not isinstance(w, dict):
        return None
    for k in (
        "customerName",
        "CustomerName",
        "accountHolderName",
        "AccountHolderName",
        "beneficiaryFullName",
        "BeneficiaryFullName",
    ):
        v = w.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()[:200]
    fn = w.get("firstName") or w.get("customerFirstName") or w.get("CustomerFirstName")
    ln = w.get("lastName") or w.get("customerLastName") or w.get("CustomerLastName")
    if isinstance(fn, str) and isinstance(ln, str):
        s = f"{fn.strip()} {ln.strip()}".strip()
        if s:
            return s[:200]
    if isinstance(fn, str) and fn.strip():
        return fn.strip()[:200]
    return None


def _account_name_from_virtual_account(va: Any) -> Optional[str]:
    """Embedly / partner payloads vary; collect common keys."""
    if not isinstance(va, dict):
        return None
    keys = (
        "accountName",
        "AccountName",
        "beneficiaryName",
        "BeneficiaryName",
        "accountTitle",
        "AccountTitle",
        "account_name",
        "beneficiary_name",
        "nubanAccountName",
        "NubanAccountName",
        "customerName",
        "CustomerName",
        "name",
        "Name",
    )
    for k in keys:
        v = va.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()[:200]
    return None


def _public_wallet_error(user) -> str | None:
    """Never expose internal env flag names or stack traces to clients."""
    raw = (user.embedly_last_error or "").strip()
    if not raw:
        return None
    lowered = raw.lower()
    if "embedly_synthetic" in lowered or "staging sample" in lowered:
        return "Wallet setup needs a valid Nigerian mobile number on your profile."
    if len(raw) > 200:
        return "Wallet setup could not be completed. Try again or contact support."
    return raw[:200]


def wallet_status_for_user(user) -> dict[str, Any]:
    """Read-only status for API (optionally refreshes balances from Embedly)."""
    terms_at = getattr(user, "embedly_wallet_terms_accepted_at", None)
    out: dict[str, Any] = {
        "embedly_configured": embedly_configured(),
        "customer_id": user.embedly_customer_id or None,
        "wallet_id": user.embedly_wallet_id or None,
        "currency_id": user.embedly_currency_id or None,
        "virtual_account": None,
        "balances": None,
        "provisioned_at": user.embedly_wallet_provisioned_at.isoformat()
        if user.embedly_wallet_provisioned_at
        else None,
        "last_error": _public_wallet_error(user),
        "registered_with_email": (user.embedly_registered_email or "").strip() or None,
        "registered_with_phone": (user.embedly_registered_phone or "").strip() or None,
        "terms_accepted": bool(terms_at),
        "terms_accepted_at": terms_at.isoformat() if terms_at else None,
        "terms_version": (getattr(user, "embedly_wallet_terms_version", "") or "").strip() or None,
        "merchant_dashboard_url": (getattr(settings, "EMBEDLY_MERCHANT_DASHBOARD_URL", "") or "").strip() or None,
    }
    if user.embedly_virtual_account_number:
        out["virtual_account"] = {
            "account_number": user.embedly_virtual_account_number,
            "bank_code": user.embedly_virtual_bank_code,
            "bank_name": user.embedly_virtual_bank_name,
        }
    if not embedly_configured() or not user.embedly_customer_id:
        return out

    cid = str(user.embedly_customer_id).strip()
    embedly_individual: Optional[str] = None
    client: Optional[EmbedlyClient] = None
    match: Optional[dict[str, Any]] = None

    # Primary display name for wallet / transfer title: official customer record from Embedly.
    try:
        client = EmbedlyClient()
        cust = client.get_customer_by_id_v1(cid)
        embedly_individual = _person_name_from_customer_row(cust)
    except EmbedlyAPIError as e:
        logger.warning("Embedly get customer by id failed for user %s: %s", user.pk, e)

    try:
        if client is None:
            client = EmbedlyClient()
        wallets = client.list_wallets_for_customer(cid)
        if user.embedly_wallet_id:
            for w in wallets:
                if str(w.get("id")) == str(user.embedly_wallet_id):
                    match = w if isinstance(w, dict) else None
                    break
        if match is None and wallets:
            w0 = wallets[0]
            match = w0 if isinstance(w0, dict) else None
        if match:
            va = match.get("virtualAccount") or {}
            if not (embedly_individual or "").strip():
                embedly_individual = _account_name_from_virtual_account(va) or _person_name_from_wallet_row(match)
            out["balances"] = {
                "available": match.get("availableBalance"),
                "ledger": match.get("ledgerBalance"),
            }
            _notify_wallet_credit_if_needed(user, match.get("availableBalance"))
    except EmbedlyAPIError as e:
        logger.warning("Embedly wallet list failed for user %s: %s", user.pk, e)

    if not (embedly_individual or "").strip():
        try:
            c = client if client is not None else EmbedlyClient()
            crow = c.find_customer_row_by_id(cid)
            embedly_individual = _person_name_from_customer_row(crow) or embedly_individual
        except EmbedlyAPIError as e:
            logger.warning("Embedly customer row lookup failed for user %s: %s", user.pk, e)

    prefix = (getattr(settings, "EMBEDLY_WALLET_ACCOUNT_TITLE_PREFIX", None) or "SuqSphere LTD").strip() or "SuqSphere LTD"
    transfer_title = _format_transfer_account_title(prefix, embedly_individual)
    va_out = out.get("virtual_account")
    if isinstance(va_out, dict):
        va_out["account_name"] = transfer_title
        if (embedly_individual or "").strip():
            va_out["embedly_individual_name"] = (embedly_individual or "").strip()
    return out


def _org_hub_account_digits() -> str:
    """Ten-digit organization hub VA from settings, or empty if not configured."""
    raw = (getattr(settings, "EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER", None) or "").strip()
    return "".join(c for c in str(raw) if c.isdigit())[:10]


def list_organization_wallets_for_operator(*, search: str = "", limit: int = 80, exclude_hub: bool = True) -> list[dict[str, Any]]:
    """
    SuqSphere users with an Embedly virtual account for operator pickers.

    Fast path: uses DB-backed wallet/account fields only (no per-row live Embedly API calls),
    so the wallet-to-wallet list opens quickly for operators.
    """
    if not embedly_configured():
        return []

    hub = _org_hub_account_digits() if exclude_hub else ""

    qs = (
        User.objects.filter(embedly_customer_id__isnull=False)
        .exclude(embedly_customer_id="")
        .filter(embedly_wallet_id__isnull=False)
        .exclude(embedly_wallet_id="")
        .filter(embedly_virtual_account_number__isnull=False)
        .exclude(embedly_virtual_account_number="")
    )
    q = (search or "").strip()
    if q:
        qs = qs.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
            | Q(embedly_virtual_account_number__icontains=q)
        )
    qs = qs.order_by("-id")[: max(1, min(int(limit or 80), 150))]

    out: list[dict[str, Any]] = []
    for u in qs:
        acct = (u.embedly_virtual_account_number or "").strip()
        if not acct:
            continue
        if len(hub) == 10 and acct == hub:
            continue
        out.append(
            {
                "user_id": u.pk,
                "username": u.username,
                "first_name": u.first_name or "",
                "last_name": u.last_name or "",
                "wallet_id": u.embedly_wallet_id or None,
                "customer_id": u.embedly_customer_id or None,
                "account_number": acct,
                # Keep balances optional in picker response; use last observed DB value for quick display.
                "available_balance": getattr(u, "embedly_last_available_balance", None),
                "ledger_balance": None,
            }
        )
    return out


def user_for_org_virtual_account(account_number: str):
    """Return the ``User`` who owns this 10-digit VA, or ``None``."""
    digits = "".join(c for c in (account_number or "") if c.isdigit())
    if len(digits) != 10:
        return None
    return (
        User.objects.filter(embedly_virtual_account_number=digits)
        .exclude(embedly_virtual_account_number__isnull=True)
        .exclude(embedly_virtual_account_number="")
        .first()
    )
