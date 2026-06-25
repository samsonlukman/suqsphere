"""Redact contact details from public profile fields."""
import re

# Nigerian / international phone patterns and email addresses in free text.
_PHONE_PATTERN = re.compile(
    r"(?<!\w)"
    r"(?:\+?\d{1,3}[\s\-]?)?"
    r"(?:\(?\d{2,4}\)?[\s\-]?)?"
    r"\d{3}[\s\-]?\d{3,4}[\s\-]?\d{3,4}"
    r"(?!\w)",
    re.IGNORECASE,
)
_EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE,
)


def redact_public_contact_info(text: str | None) -> str:
    """Strip phone-like numbers and emails from bios shown to other users."""
    if not text:
        return ""
    cleaned = _EMAIL_PATTERN.sub("[contact hidden]", str(text))
    cleaned = _PHONE_PATTERN.sub("[contact hidden]", cleaned)
    return cleaned.strip()
