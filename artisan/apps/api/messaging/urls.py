from django.urls import path

from messaging.views import MessagingStubView

urlpatterns = [
    path("", MessagingStubView.as_view(), name="artisan-messaging-stub"),
]
