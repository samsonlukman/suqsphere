from django.urls import path

from users.views.me import FCMTokenView, MeView

urlpatterns = [
    path("", MeView.as_view(), name="me"),
    path("fcm-token/", FCMTokenView.as_view(), name="me-fcm-token"),
]
