import bcrypt
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from users.models import OTPCode


OTP_LENGTH = 6
OTP_EXPIRY_MINUTES = 5
OTP_MAX_ATTEMPTS = 5


def generate_otp_code() -> str:
    import secrets

    return f"{secrets.randbelow(10**OTP_LENGTH):0{OTP_LENGTH}d}"


def hash_otp_code(code: str) -> str:
    return bcrypt.hashpw(code.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_otp_code(code: str, code_hash: str) -> bool:
    try:
        return bcrypt.checkpw(code.encode("utf-8"), code_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def normalize_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("234") and len(digits) == 13:
        return f"+{digits}"
    if digits.startswith("0") and len(digits) == 11:
        return f"+234{digits[1:]}"
    if len(digits) == 10:
        return f"+234{digits}"
    if phone.startswith("+") and len(digits) >= 10:
        return f"+{digits}"
    raise ValueError("Enter a valid Nigerian phone number.")


def create_otp(phone: str) -> tuple[OTPCode, str]:
    """Create OTP record; returns (instance, plaintext code for SMS dispatch)."""
    normalized = normalize_phone(phone)
    code = generate_otp_code()
    otp = OTPCode.objects.create(
        phone=normalized,
        code_hash=hash_otp_code(code),
        expires_at=timezone.now() + timedelta(minutes=OTP_EXPIRY_MINUTES),
    )
    if settings.DEBUG:
        # Dev-only visibility; production should send via SMS provider.
        otp._dev_plaintext_code = code  # type: ignore[attr-defined]
    return otp, code


def verify_otp(phone: str, code: str) -> OTPCode:
    normalized = normalize_phone(phone)
    otp = (
        OTPCode.objects.filter(phone=normalized, consumed_at__isnull=True)
        .order_by("-created_at")
        .first()
    )
    if otp is None:
        raise OTPError("No active verification code for this phone.", code="not_found")

    if otp.is_expired:
        raise OTPError("Verification code has expired.", code="expired")

    if otp.attempts >= OTP_MAX_ATTEMPTS:
        raise OTPError("Too many attempts. Request a new code.", code="max_attempts")

    if not verify_otp_code(code, otp.code_hash):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        raise OTPError("Invalid verification code.", code="invalid")

    otp.consumed_at = timezone.now()
    otp.save(update_fields=["consumed_at"])
    return otp


class OTPError(Exception):
    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.code = code
