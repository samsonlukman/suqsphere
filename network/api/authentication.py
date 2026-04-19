from rest_framework.authentication import TokenAuthentication


class LenientTokenAuthentication(TokenAuthentication):
    """
    Accepts normal DRF token auth, but *ignores* common bad placeholders that some
    older clients accidentally send (e.g. "Authorization: Token undefined").

    This allows other authenticators (e.g. SessionAuthentication) to run instead
    of hard-failing with 401 due to an invalid placeholder token.
    """

    def authenticate(self, request):
        auth = request.META.get("HTTP_AUTHORIZATION", "")
        if auth:
            parts = auth.split()
            if len(parts) >= 2 and parts[0].lower() == "token":
                token = parts[1].strip()
                if token.lower() in {"undefined", "null", "none", ""}:
                    return None
        return super().authenticate(request)

