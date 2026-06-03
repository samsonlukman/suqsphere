"""Strip HTML from user-generated text (reviews, comments, posts)."""
import bleach

# Plain text only — no tags or attributes.
def sanitize_user_text(value: str, *, max_length: int | None = None) -> str:
    if value is None:
        return ""
    cleaned = bleach.clean(str(value), tags=[], attributes={}, strip=True)
    cleaned = cleaned.strip()
    if max_length is not None and len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return cleaned
