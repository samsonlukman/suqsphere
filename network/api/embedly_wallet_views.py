from django.conf import settings
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from network.embedly_client import EmbedlyAPIError
from network.embedly_service import (
    KYC_REQUIRED_NEXT_OF_KIN_FIELDS,
    KYC_REQUIRED_PERSONAL_FIELDS,
    nigerian_states_for_api,
    provision_embedly_wallet,
    wallet_status_for_user,
)

# Only these keys may be forwarded from the client — never merge profile/DB fields into KYC here.
_ALLOWED_WALLET_KYC_KEYS = frozenset(
    {
        "firstName",
        "middleName",
        "lastName",
        "dob",
        "emailAddress",
        "mobileNumber",
        "state",
        "city",
        "address",
        "bvn",
        "pepDeclaration",
        "gender",
        "maritalStatus",
        "employmentStatus",
        "occupation",
        "sourceOfFunds",
        "passportUrl",
        "mothersMaidenName",
        "customerTierId",
        "nextOfKin",
    }
) | frozenset(KYC_REQUIRED_NEXT_OF_KIN_FIELDS)
from network.models import User

# Bump when legal text changes; client sends this on consent + provision.
WALLET_TERMS_VERSION = "2026-02-20"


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
    """Profile hints for the in-app KYC form (Embedly individual customer)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        u = request.user
        state_label = _state_display(u)
        country = (u.country or "Nigeria").strip()
        default_addr = ", ".join(x for x in [state_label, country] if x)
        default_dob = (getattr(settings, "EMBEDLY_DEFAULT_DOB", None) or "1990-01-15T00:00:00").strip()
        return Response(
            {
                "terms_version": WALLET_TERMS_VERSION,
                "terms_accepted": bool(getattr(u, "embedly_wallet_terms_accepted_at", None)),
                "merchant_dashboard_url": getattr(settings, "EMBEDLY_MERCHANT_DASHBOARD_URL", ""),
                "nigerian_states": nigerian_states_for_api(),
                "required_personal_fields": list(KYC_REQUIRED_PERSONAL_FIELDS),
                "suggested": {
                    "firstName": (u.first_name or "").strip(),
                    "middleName": "NMN",
                    "lastName": (u.last_name or "").strip(),
                    "emailAddress": (u.email or "").strip(),
                    "mobileNumber": (u.phone_number or "").strip(),
                    "state": (getattr(u, "state", None) or "").strip(),
                    "city": "",
                    "address": default_addr or f"Lagos, {country}",
                    "dob": default_dob[:32],
                },
                "required_next_of_kin_fields": list(KYC_REQUIRED_NEXT_OF_KIN_FIELDS),
                "wallet": wallet_status_for_user(u),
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
        body = dict(request.data)
        for noise in ("accepted", "terms_version", "ok"):
            body.pop(noise, None)
        body = {k: v for k, v in body.items() if k in _ALLOWED_WALLET_KYC_KEYS}
        try:
            data = provision_embedly_wallet(request.user, kyc=body)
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
