"""Classify and attach chat / story-reply files."""
import os
from django.core.files.base import ContentFile

from network.models import Message
from network.utils.upload_validation import BLOCKED_EXTENSIONS, STORY_MAX_FILE_BYTES
from network.utils.video_transcode import probe_duration_seconds, trim_video_in_place

CHAT_VIDEO_MAX_SECONDS = 180
CHAT_MAX_FILE_BYTES = STORY_MAX_FILE_BYTES

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".3gp"}
AUDIO_EXTS = {".mp3", ".m4a", ".aac", ".wav", ".ogg", ".caf", ".mpeg", ".mpga"}
FILE_EXTS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".csv", ".zip"}

IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/gif", "image/webp", "image/heic", "image/heif", "image/bmp"}
VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/x-m4v", "video/webm", "video/3gpp"}
AUDIO_TYPES = {
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/aac",
    "audio/wav",
    "audio/x-wav",
    "audio/ogg",
    "audio/x-caf",
    "audio/m4a",
}


def request_text(request):
    data = getattr(request, "data", None) or {}
    raw = None
    if hasattr(data, "get"):
        for key in ("content", "message", "text", "caption"):
            raw = data.get(key)
            if raw not in (None, ""):
                break
    if isinstance(raw, (list, tuple)):
        raw = raw[0] if raw else ""
    if raw is None or hasattr(raw, "read"):
        return ""
    return str(raw).strip()


def _file_stub(value):
    if isinstance(value, dict) and (value.get("uri") or value.get("name") or value.get("type")):
        return True
    return False


def request_upload(request):
    files = getattr(request, "FILES", None)
    if files:
        for key in ("file", "attachment", "media", "image", "video"):
            uploaded = files.get(key)
            if uploaded:
                return uploaded
        for uploaded in files.values():
            if uploaded:
                return uploaded
    data = getattr(request, "data", None)
    if hasattr(data, "get"):
        for key in ("file", "attachment", "media", "image", "video"):
            if _file_stub(data.get(key)):
                raise ValueError("The file did not upload. Please try again.")
    return None


def classify_upload(uploaded):
    if not uploaded:
        raise ValueError("No file was attached")
    size = getattr(uploaded, "size", None)
    if size and size > CHAT_MAX_FILE_BYTES:
        raise ValueError("This file is too large. Use a file under 80 MB.")
    name = (getattr(uploaded, "name", "") or "file").lower()
    ext = os.path.splitext(name)[1]
    mime = (getattr(uploaded, "content_type", "") or "").lower().split(";")[0].strip()
    if ext in BLOCKED_EXTENSIONS:
        raise ValueError("This file type is not allowed")
    if ext in IMAGE_EXTS or mime in IMAGE_TYPES:
        return Message.ATTACH_IMAGE
    if ext in VIDEO_EXTS or mime in VIDEO_TYPES:
        return Message.ATTACH_VIDEO
    if ext in AUDIO_EXTS or mime.startswith("audio/") or mime in AUDIO_TYPES:
        return Message.ATTACH_AUDIO
    if ext in FILE_EXTS or mime in (
        "application/pdf",
        "application/zip",
        "text/plain",
        "text/csv",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-powerpoint",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ):
        return Message.ATTACH_FILE
    raise ValueError("This file type is not allowed")


def attach_encrypted_upload(message, uploaded, kind=None):
    size = getattr(uploaded, "size", None)
    if size and size > CHAT_MAX_FILE_BYTES:
        raise ValueError("This file is too large. Use a file under 80 MB.")
    allowed = {Message.ATTACH_IMAGE, Message.ATTACH_VIDEO, Message.ATTACH_AUDIO, Message.ATTACH_FILE}
    if kind not in allowed:
        kind = Message.ATTACH_FILE
    filename = os.path.basename(getattr(uploaded, "name", "") or "file.enc")[:200]
    if not filename.lower().endswith(".enc"):
        filename = f"{filename}.enc"
    message.attachment = uploaded
    message.attachment_kind = kind
    message.attachment_name = filename
    message.attachment_mime = "application/octet-stream"
    message.save(update_fields=["attachment", "attachment_kind", "attachment_name", "attachment_mime"])
    return message


def attach_upload(message, uploaded):
    kind = classify_upload(uploaded)
    filename = os.path.basename(getattr(uploaded, "name", "") or "file")[:200]
    message.attachment = uploaded
    message.attachment_kind = kind
    message.attachment_name = filename
    message.attachment_mime = (getattr(uploaded, "content_type", "") or "")[:120]
    message.save(update_fields=["attachment", "attachment_kind", "attachment_name", "attachment_mime"])
    if kind == Message.ATTACH_VIDEO and message.attachment and hasattr(message.attachment, "path"):
        path = message.attachment.path
        duration = probe_duration_seconds(path) or 0
        if duration > CHAT_VIDEO_MAX_SECONDS:
            trim_video_in_place(path, 0, CHAT_VIDEO_MAX_SECONDS, max_duration=CHAT_VIDEO_MAX_SECONDS)
    return message


def snapshot_story(message, story):
    message.story = story
    message.story_caption = (story.caption or "")[:500]
    message.story_media_type = story.media_type or ""
    source = story.thumbnail if getattr(story, "thumbnail", None) else (
        story.media if story.media_type == "image" and story.media else None
    )
    if source:
        try:
            source.open("rb")
            data = source.read()
            source.close()
            ext = os.path.splitext(source.name or "")[1] or ".jpg"
            message.story_preview.save(
                f"story_{story.id}_reply{ext}",
                ContentFile(data),
                save=False,
            )
        except Exception:
            pass
    message.save(update_fields=["story", "story_caption", "story_media_type", "story_preview"])
    return message


def absolute_file_url(field, request=None):
    if not field:
        return None
    try:
        url = field.url
    except ValueError:
        return None
    if url.startswith("http://") or url.startswith("https://"):
        return url
    if request:
        return request.build_absolute_uri(url)
    from django.conf import settings
    base = getattr(settings, "FRONTEND_URL", None) or "https://fourteenfortyeight.com"
    return base.rstrip("/") + (url if url.startswith("/") else "/" + url)
