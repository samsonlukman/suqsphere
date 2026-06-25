"""Validate uploaded images — block SVG/HTML and other active content."""
import os

BLOCKED_EXTENSIONS = {
    ".svg",
    ".svgz",
    ".html",
    ".htm",
    ".xml",
    ".xhtml",
    ".xsl",
    ".xslt",
    ".js",
    ".mjs",
    ".php",
    ".asp",
    ".aspx",
}

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif", ".bmp"}

ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/pjpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "image/heic",
    "image/heif",
    "image/bmp",
    "application/octet-stream",
}


def validate_uploaded_image(uploaded_file) -> str | None:
    """Return an error message if invalid, else None."""
    if not uploaded_file:
        return None
    name = (getattr(uploaded_file, "name", "") or "").lower()
    ext = os.path.splitext(name)[1]
    if ext in BLOCKED_EXTENSIONS:
        return "This file type is not allowed. Use JPEG, PNG, GIF, or WebP."
    if ext in ALLOWED_EXTENSIONS:
        return None
    if ext:
        return "This file type is not allowed. Use JPEG, PNG, GIF, or WebP."
    content_type = (getattr(uploaded_file, "content_type", "") or "").lower().split(";")[0].strip()
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        return "This file type is not allowed. Use JPEG, PNG, GIF, or WebP."
    return None


def validate_uploaded_images(files) -> str | None:
    """Validate a list of uploaded files; return first error or None."""
    for f in files or []:
        err = validate_uploaded_image(f)
        if err:
            return err
    return None
