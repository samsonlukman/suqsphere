from django.urls import path

from notifications.views import NotificationsStubView

urlpatterns = [
    path("", NotificationsStubView.as_view(), name="artisan-notifications-stub"),
]
