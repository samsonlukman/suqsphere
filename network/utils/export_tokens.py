"""Opaque short-lived tokens for account ZIP export (browser download)."""
import secrets

from django.core.cache import cache
from django.contrib.auth import get_user_model

User = get_user_model()

EXPORT_CACHE_PREFIX = "acct_export_dl:"
EXPORT_TTL_SECONDS = 60


def _client_ip(request) -> str:
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "") or ""


def mint_export_download_token(user, request) -> str:
    token = secrets.token_urlsafe(32)
    cache.set(
        f"{EXPORT_CACHE_PREFIX}{token}",
        {"user_id": user.pk, "ip": _client_ip(request)},
        EXPORT_TTL_SECONDS,
    )
    return token


def resolve_export_download_token(token: str, request) -> User | None:
    if not token or len(token) < 16:
        return None
    payload = cache.get(f"{EXPORT_CACHE_PREFIX}{token}")
    if not payload:
        return None
    if payload.get("ip") != _client_ip(request):
        return None
    try:
        return User.objects.get(pk=payload["user_id"])
    except User.DoesNotExist:
        return None
