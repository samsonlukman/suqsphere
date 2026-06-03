"""project4 URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.views.generic import RedirectView
from django.urls import include, path, re_path
from django.conf import settings
from django.conf.urls.static import static
from network.api.assetlinks_views import assetlinks_json
from network.api.apple_app_site_association_views import apple_app_site_association
from network.api.app_ads_views import app_ads_txt
from network.views import page_not_found
from network.admin_login_views import admin_login
from ileyaorders.views import WaitlistCreateAPIView, ileya2026_landing, ileya26_dev, lagos_rams_location

handler404 = page_not_found

urlpatterns = [
    # Favicon / app icons (served from static; users can replace the files)
    path("favicon.ico", RedirectView.as_view(url="/static/landing/favicon.png", permanent=True)),
    path("apple-touch-icon.png", RedirectView.as_view(url="/static/landing/apple-touch-icon.png", permanent=True)),
    path("site.webmanifest", RedirectView.as_view(url="/static/landing/site.webmanifest", permanent=True)),
    path("admin/login/", admin_login, name="admin_login"),
    path("admin/", admin.site.urls),
    # Android App Links verification (must be before other includes)
    path('.well-known/assetlinks.json', assetlinks_json, name='assetlinks_json'),
    # iOS Universal Links verification
    path('.well-known/apple-app-site-association', apple_app_site_association, name='apple_app_site_association'),
    path('apple-app-site-association', apple_app_site_association, name='apple_app_site_association_root'),
    # IAB app-ads.txt for ad inventory (e.g. AdMob) – must be at domain root
    path('app-ads.txt', app_ads_txt, name='app_ads_txt'),
    path('app-ads.txt/', app_ads_txt, name='app_ads_txt_slash'),
    path("ileya-order", ileya2026_landing, name="ileya_order_noslash"),
    path("ileya-order/", ileya2026_landing, name="ileya_order"),
    path("lagos-rams-location", lagos_rams_location, name="lagos_rams_location_noslash"),
    path("lagos-rams-location/", lagos_rams_location, name="lagos_rams_location"),
    path("ileya26-dev", ileya26_dev, name="ileya26_dev_noslash"),
    path("ileya26-dev/", ileya26_dev, name="ileya26_dev"),
    path("api/waitlist/", WaitlistCreateAPIView.as_view(), name="api_waitlist"),
    path("", include("network.urls")),
    path('', include('network.routing')),
]

# Serve media files
# In production, nginx should handle this, but we provide a fallback
if settings.DEBUG:
    # Development: use Django's static file serving
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    # Production: optional custom view for better video streaming support
    # Note: nginx should handle media files in production for better performance
    from network.api.media_views import serve_media_file
    urlpatterns += [
        re_path(r'^media/(?P<file_path>.*)$', serve_media_file, name='serve_media'),
    ]