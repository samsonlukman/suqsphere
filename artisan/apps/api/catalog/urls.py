from django.urls import path

from catalog.views import CatalogStubView

urlpatterns = [
    path("", CatalogStubView.as_view(), name="artisan-catalog-stub"),
]
