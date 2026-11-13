"""Browser CSRF failures should never strand a person on Django's 403 page."""

import logging

from django.middleware.csrf import get_token
from django.shortcuts import redirect
from django.views.csrf import csrf_failure as django_csrf_failure

logger = logging.getLogger("django.security.csrf")


def csrf_failure(request, reason=""):
    logger.warning(
        "CSRF rejected %s %s origin=%s referer=%s reason=%s",
        request.method,
        request.path,
        request.META.get("HTTP_ORIGIN", ""),
        request.META.get("HTTP_REFERER", ""),
        reason,
    )
    wants_html = "text/html" in (request.headers.get("Accept") or "")
    if request.method == "POST" and wants_html:
        get_token(request)
        path = request.path or "/"
        if path.startswith("/auction/login"):
            next_url = request.POST.get("next") or "/auction/"
            return redirect(f"/auction/login/?next={next_url}")
        if path.rstrip("/") in ("/login", "/network/login") or path.endswith("/login"):
            return redirect(request.get_full_path() if request.GET else path)
        return redirect(path)
    return django_csrf_failure(request, reason=reason)
