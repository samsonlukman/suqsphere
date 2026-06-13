from django.urls import path

from payments.views import PaymentsStubView

urlpatterns = [
    path("", PaymentsStubView.as_view(), name="artisan-payments-stub"),
]
