"""
Server-side scan for objectionable text (UGC). Extend via settings.OBJECTIONABLE_WORDS_EXTRA.
"""
import re
from django.conf import settings

# Multi-word and unambiguous terms; avoid short substrings that match normal words.
_DEFAULT_TERMS = [
    "kill yourself",
    "kys",
    "nazi",
    "child porn",
    "suicide bait",
]


def _terms():
    out = list(_DEFAULT_TERMS)
    extra = getattr(settings, "OBJECTIONABLE_WORDS_EXTRA", None) or []
    out.extend([t.lower() for t in extra if isinstance(t, str) and len(t.strip()) > 2])
    return out


def scan_text_for_objectionable_content(text: str):
    """Returns (is_flagged: bool, matched_term: str | None)."""
    if not text or not str(text).strip():
        return False, None
    lowered = re.sub(r"[\s_\-]+", " ", text.lower())
    for term in _terms():
        if term in lowered:
            return True, term
    # Short slurs / words: word-boundary only
    for w in getattr(settings, "OBJECTIONABLE_WORDS_STRICT", None) or []:
        if not isinstance(w, str) or len(w) < 3:
            continue
        if re.search(r"\b" + re.escape(w.lower()) + r"\b", lowered):
            return True, w
    return False, None


def validate_user_text(text: str):
    """Returns None if OK, or dict suitable for Response(..., status=400)."""
    bad, _term = scan_text_for_objectionable_content(text or "")
    if bad:
        return {
            "error": "This content violates our community guidelines.",
            "code": "objectionable_content",
            "detail": "Your message was blocked by our content filter.",
        }
    return None
