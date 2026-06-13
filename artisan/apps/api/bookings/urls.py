from django.urls import path

from bookings.views import BookingsStubView

urlpatterns = [
    path("", BookingsStubView.as_view(), name="artisan-bookings-stub"),
]
