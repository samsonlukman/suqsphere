"""
Mirror DRF auth tokens into an HttpOnly cookie for legacy mobile clients.

Store builds post with raw axios + session cookies only (no Authorization header).
We persist the token in a cookie whenever we know it (login, token header, or valid
session) so multipart uploads that omit the header still authenticate.
"""

from rest_framework.authtoken.models import Token

AUTH_TOKEN_COOKIE_NAME = "suqsphere_auth_token"
AUTH_TOKEN_COOKIE_MAX_AGE = 60 * 60 * 24 * 365  # 1 year


def set_auth_token_cookie(response, token_key: str) -> None:
    if not token_key:
        return
    response.set_cookie(
        AUTH_TOKEN_COOKIE_NAME,
        token_key,
        max_age=AUTH_TOKEN_COOKIE_MAX_AGE,
        secure=True,
        httponly=True,
        samesite="Lax",
    )


def _extract_bearer_token(authorization_header: str):
    if not authorization_header:
        return None
    parts = authorization_header.split()
    if len(parts) != 2 or parts[0].lower() != "token":
        return None
    token = parts[1].strip()
    if not token or token.lower() in {"undefined", "null", "none"}:
        return None
    return token


def _token_key_for_user(user):
    if not user or not getattr(user, "is_authenticated", False):
        return None
    token, _ = Token.objects.get_or_create(user=user)
    return token.key


class AuthTokenCookieMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.META.get("HTTP_AUTHORIZATION"):
            cookie_token = request.COOKIES.get(AUTH_TOKEN_COOKIE_NAME)
            if cookie_token:
                request.META["HTTP_AUTHORIZATION"] = f"Token {cookie_token}"
            elif getattr(request, "user", None) and request.user.is_authenticated:
                session_token = _token_key_for_user(request.user)
                if session_token:
                    request.META["HTTP_AUTHORIZATION"] = f"Token {session_token}"

        response = self.get_response(request)

        header_token = _extract_bearer_token(request.META.get("HTTP_AUTHORIZATION", ""))
        if header_token:
            set_auth_token_cookie(response, header_token)
        elif getattr(request, "user", None) and request.user.is_authenticated:
            session_token = _token_key_for_user(request.user)
            if session_token:
                set_auth_token_cookie(response, session_token)
        return response
