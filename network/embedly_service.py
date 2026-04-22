"""
Provision Embedly individual customers + NGN wallets (virtual accounts) for SuqSphere users.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from network.embedly_client import EmbedlyAPIError, EmbedlyClient
from network.models import NIGERIAN_STATES

logger = logging.getLogger(__name__)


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
    user, client: EmbedlyClient, *, email: str, mobile: str
) -> dict[str, Any]:
    org = client.organization_id
    if not org:
        raise EmbedlyAPIError("EMBEDLY_ORGANIZATION_ID is not set", status_code=500)
    city = (getattr(user, "state", None) or "Lagos") or "Lagos"
    address = f"{city}, {(user.country or 'Nigeria')}"
    dob = (getattr(settings, "EMBEDLY_DEFAULT_DOB", None) or "1990-01-15T00:00:00").strip()
    passport = (getattr(settings, "EMBEDLY_PASSPORT_PLACEHOLDER_URL", "") or "").strip() or "https://example.com/id.jpg"
    fname = (user.first_name or user.username or "User")[:80]
    lname = (user.last_name or "SuqSphere")[:80]
    return {
        "organizationId": org,
        "firstName": fname,
        "middleName": "",
        "lastName": lname,
        "dob": dob,
        "customerTypeId": client.get_individual_customer_type_id(),
        "customerTierId": 0,
        "alias": (user.username or str(user.pk))[:64],
        "countryId": client.get_nigeria_country_id(),
        "city": str(city)[:80],
        "address": address[:250],
        "mobileNumber": mobile,
        "emailAddress": email[:120],
        "gender": "Male",
        "maritalStatus": "Single",
        "pepDeclaration": False,
        "employmentStatus": "Employed",
        "occupation": "Engineer",
        "sourceOfFunds": "MonthlySalary",
        "passportUrl": passport[:500],
        "mothersMaidenName": "NA",
        "nextOfKin": {
            "surname": lname,
            "firstName": fname,
            "otherNames": "",
            "relationship": "Friend",
            "mobileNumber": mobile,
            "address": address[:250],
        },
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


def _provision_embedly_wallet_legacy(user) -> dict[str, Any]:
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
        display = _user_display_name(u)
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
                payload = _build_customer_payload(u, client, email=email, mobile=mobile)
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
    """Mobile app path: user accepted terms + full KYC payload."""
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

        # If we previously linked a partner customer that does not match this KYC, drop it so BVN runs on a new profile.
        if u.embedly_customer_id and not u.embedly_wallet_id:
            existing_row = client.find_customer_row_by_id(str(u.embedly_customer_id))
            if existing_row and not _embedly_customer_row_matches_kyc_names(existing_row, nk):
                u.embedly_customer_id = None
                u.embedly_last_error = ""
                u.save(
                    update_fields=[
                        "embedly_customer_id",
                        "embedly_last_error",
                        "embedly_registered_email",
                        "embedly_registered_phone",
                    ]
                )

        if not u.embedly_customer_id:
            row = client.find_customer_row_by_email(email.lower())
            if row and _embedly_customer_row_matches_kyc_names(row, nk):
                cid = str(row.get("id") or "")
                if cid:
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
            elif row:
                raise EmbedlyAPIError(
                    "This email is already registered with a different first or last name. "
                    "Use the same names as that registration, or use a different email that matches your BVN.",
                    status_code=400,
                )

            if not u.embedly_customer_id:
                payload = _build_individual_customer_body_from_kyc(u, client, nk)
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

        prod_bvn = None if client.use_staging else nk["bvn"]
        widata = _create_or_sync_wallet(
            client, u, currency_id, display, production_bvn=prod_bvn
        )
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


def provision_embedly_wallet(
    user,
    kyc: Optional[dict[str, Any]] = None,
    *,
    bypass_terms_and_kyc_for_cli: bool = False,
) -> dict[str, Any]:
    """
    Create Embedly customer (v2) and NGN wallet if missing.

    Mobile app: pass full ``kyc`` dict and ensure the user has accepted wallet terms (see API).
    Management command: pass ``bypass_terms_and_kyc_for_cli=True`` for legacy profile-based provisioning.
    """
    if bypass_terms_and_kyc_for_cli:
        return _provision_embedly_wallet_legacy(user)
    if not isinstance(kyc, dict) or not kyc:
        raise EmbedlyAPIError(
            "Complete KYC fields are required. Use the Wallet screen in the SuqSphere app.",
            status_code=400,
        )
    return _provision_embedly_wallet_from_app_kyc(user, kyc)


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
        "last_error": (user.embedly_last_error or "").strip() or None,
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
    try:
        client = EmbedlyClient()
        wallets = client.list_wallets_for_customer(user.embedly_customer_id)
        match = None
        if user.embedly_wallet_id:
            for w in wallets:
                if str(w.get("id")) == str(user.embedly_wallet_id):
                    match = w
                    break
        if match is None and wallets:
            match = wallets[0]
        if match:
            va = match.get("virtualAccount") or {}
            acc_name = va.get("accountName") or va.get("beneficiaryName") or va.get("accountTitle")
            if isinstance(out.get("virtual_account"), dict) and acc_name:
                out["virtual_account"]["account_name"] = str(acc_name)[:200]
            elif acc_name and not out.get("virtual_account"):
                out["virtual_account"] = {"account_name": str(acc_name)[:200]}
            out["balances"] = {
                "available": match.get("availableBalance"),
                "ledger": match.get("ledgerBalance"),
            }
    except EmbedlyAPIError as e:
        logger.warning("Embedly wallet list failed for user %s: %s", user.pk, e)
    return out
