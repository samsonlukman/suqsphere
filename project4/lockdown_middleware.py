from django.http import HttpResponseRedirect


class WebLockdownMiddleware:
    """
    Temporarily disable the Django-rendered web app and allow only:
      - '/' (marketing landing page)
      - '/api/' (mobile app API)
      - '/admin/' (Django admin)
      - '/static/' and '/media/' (assets)
      - '/.well-known/' (app links, etc.)
      - '/ws/' (websocket endpoints for mobile, if used)

    Everything else is redirected to '/'.
    """

    def __init__(self, get_response):
        self.get_response = get_response

        self.allowed_exact = {
            "/",
            "/favicon.ico",
            "/apple-touch-icon.png",
            "/site.webmanifest",
            "/robots.txt",
            "/sitemap.xml",
            "/google8204e97edd9de40d.html",
        }
        self.allowed_prefixes = (
            "/api/",
            "/admin/",
            "/static/",
            "/media/",
            "/.well-known/",
            "/ws/",
        )

    def __call__(self, request):
        path = request.path or "/"

        # Allow exact paths
        if path in self.allowed_exact:
            return self.get_response(request)

        # Allow whitelisted prefixes
        for pfx in self.allowed_prefixes:
            if path.startswith(pfx):
                return self.get_response(request)

        # Block everything else
        return HttpResponseRedirect("/")

