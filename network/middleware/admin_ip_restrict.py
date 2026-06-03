"""Optional IP allowlist for /admin/ (set ADMIN_ALLOWED_IPS in settings)."""
from django.conf import settings
from django.http import HttpResponseForbidden


def _client_ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


class AdminIPRestrictMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        allowed = getattr(settings, "ADMIN_ALLOWED_IPS", None) or []
        if allowed and request.path.startswith("/admin"):
            ip = _client_ip(request)
            if ip not in allowed:
                return HttpResponseForbidden("Forbidden")
        return self.get_response(request)
