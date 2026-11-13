"""Make CSRF succeed even when the browser still holds leftover csrftoken cookies.

Django only reads one cookie per name. After HTTPS/proxy and framework upgrades,
browsers often send two `csrftoken` values (old masked 64-char + new 32-char,
or host-only + Domain=). The form token matches one of them; Django may pick
the other and return 403. Refresh "fixes" it because the next GET is built
from whichever cookie won. Users should not have to clear cookies.
"""

from __future__ import annotations

from urllib.parse import unquote

from django.conf import settings
from django.middleware.csrf import (
    CSRF_SECRET_LENGTH,
    CSRF_TOKEN_LENGTH,
    CsrfViewMiddleware,
    InvalidTokenFormat,
    RejectRequest,
    _check_token_format,
    _does_token_match,
    _unmask_cipher_token,
)


def _cookie_values(header: str, name: str) -> list[str]:
    found: list[str] = []
    for part in (header or "").split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        key, _, raw = part.partition("=")
        if key.strip() != name:
            continue
        value = unquote(raw.strip().strip('"'))
        if value and value not in found:
            found.append(value)
    return found


def _secret(cookie_value: str) -> str | None:
    try:
        _check_token_format(cookie_value)
    except InvalidTokenFormat:
        return None
    if len(cookie_value) == CSRF_TOKEN_LENGTH:
        try:
            return _unmask_cipher_token(cookie_value)
        except Exception:
            return None
    if len(cookie_value) == CSRF_SECRET_LENGTH:
        return cookie_value
    return None


def _submitted_token(request) -> str:
    token = ""
    if request.method not in ("GET", "HEAD", "OPTIONS", "TRACE"):
        try:
            token = request.POST.get("csrfmiddlewaretoken") or ""
        except Exception:
            token = ""
        if not token:
            token = request.META.get(settings.CSRF_HEADER_NAME, "") or ""
    return token.strip()


def _token_matches_cookie(submitted: str, cookie_value: str) -> bool:
    secret = _secret(cookie_value)
    if not secret:
        return False
    try:
        _check_token_format(submitted)
    except InvalidTokenFormat:
        return False
    try:
        return _does_token_match(submitted, secret)
    except Exception:
        return False


def reconcile_csrf_cookies(request) -> None:
    name = settings.CSRF_COOKIE_NAME
    values = _cookie_values(request.META.get("HTTP_COOKIE") or "", name)
    aliases = _cookie_values(request.META.get("HTTP_COOKIE") or "", "csrftoken")
    if name != "csrftoken":
        for value in aliases:
            if value not in values:
                values.append(value)
    if not values:
        return

    submitted = _submitted_token(request)
    chosen = values[-1]
    if submitted:
        for value in values:
            if _token_matches_cookie(submitted, value):
                chosen = value
                break

    request.COOKIES[name] = chosen
    secret = _secret(chosen)
    if secret:
        request.META["CSRF_COOKIE"] = secret


def _expire_stray_csrf_cookies(request, response) -> None:
    """Drop Domain-scoped duplicates so the host-only cookie is the only one left."""
    if settings.DEBUG:
        return
    host = (request.get_host() or "").split(":")[0].lower()
    if not host.endswith("fourteenfortyeight.com") and not host.endswith("suqsphere.com"):
        return
    name = settings.CSRF_COOKIE_NAME
    path = getattr(settings, "CSRF_COOKIE_PATH", "/")
    secure = not settings.DEBUG
    samesite = getattr(settings, "CSRF_COOKIE_SAMESITE", "Lax")
    extras = {
        ".fourteenfortyeight.com",
        "fourteenfortyeight.com",
        "www.fourteenfortyeight.com",
        ".suqsphere.com",
        "suqsphere.com",
        "www.suqsphere.com",
    }
    extras.discard(host)
    for domain in extras:
        response.set_cookie(
            name,
            "",
            max_age=0,
            path=path,
            domain=domain,
            secure=secure,
            httponly=False,
            samesite=samesite,
        )


def origin_ok(request) -> bool:
    """Same origin/referer rule Django uses, without the token cookie check."""
    mw = CsrfViewMiddleware(lambda r: None)
    if "HTTP_ORIGIN" in request.META:
        return bool(mw._origin_verified(request))
    if request.is_secure():
        try:
            mw._check_referer(request)
            return True
        except RejectRequest:
            return False
    return True


class CsrfCookieReconcileMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        reconcile_csrf_cookies(request)
        response = self.get_response(request)
        _expire_stray_csrf_cookies(request, response)
        return response
