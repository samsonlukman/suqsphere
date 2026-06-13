from django.urls import include, path

from common.views import HealthView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/", include("users.auth_urls")),
    path("me/", include("users.me_urls")),
    path("catalog/", include("catalog.urls")),
    path("bookings/", include("bookings.urls")),
    path("messaging/", include("messaging.urls")),
    path("payments/", include("payments.urls")),
    path("notifications/", include("notifications.urls")),
]
