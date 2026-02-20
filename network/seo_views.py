import os

from django.conf import settings
from django.http import HttpResponse


def robots_txt(_request):
    """
    Allow indexing of the homepage only for general crawlers.
    Do NOT use Disallow: / so that app-ads.txt can be crawled (required by AdMob).
    """
    content = "\n".join(
        [
            "# AdMob/app-ads.txt: these user-agents must be able to crawl /app-ads.txt",
            "User-agent: Google-adstxt",
            "Allow: /app-ads.txt",
            "Disallow:",
            "",
            "User-agent: Mediapartners-Google",
            "Allow: /app-ads.txt",
            "Disallow:",
            "",
            "# General crawlers: allow homepage and app-ads.txt; disallow app/api/admin",
            "User-agent: *",
            "Allow: /app-ads.txt",
            "Allow: /$",
            "Disallow: /app/",
            "Disallow: /admin/",
            "Disallow: /api/",
            "",
            "Sitemap: https://suqsphere.com/sitemap.xml",
            "",
        ]
    )
    return HttpResponse(content, content_type="text/plain; charset=utf-8")


def sitemap_xml(_request):
    """
    Minimal sitemap containing only the homepage.
    """
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://suqsphere.com/</loc>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
"""
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")


def google_html_verification(_request):
    """
    Google Search Console HTML file verification.
    URL must be: /google8204e97edd9de40d.html
    """
    filename = "google8204e97edd9de40d.html"

    # Prefer serving from a real file so you can replace it without touching code.
    candidates = [
        os.path.join(settings.BASE_DIR, "static", filename),
        os.path.join(settings.BASE_DIR, "network", "static", filename),
        getattr(settings, "STATIC_ROOT", None) and os.path.join(settings.STATIC_ROOT, filename),
    ]
    for p in candidates:
        if p and os.path.exists(p) and os.path.isfile(p):
            with open(p, "rb") as f:
                return HttpResponse(f.read(), content_type="text/html; charset=utf-8")

    # Fallback (still valid for Google if file not present)
    return HttpResponse(
        f"google-site-verification: {filename}\n",
        content_type="text/html; charset=utf-8",
    )

