"""
Set all products to use NGN currency. Creates NGN currency if missing.
Usage: python manage.py set_products_currency_ngn
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from network.models import Product, Currency


class Command(BaseCommand):
    help = "Set all products and all Currency rows to NGN"

    def handle(self, *args, **options):
        with transaction.atomic():
            # Get or create NGN currency
            ngn, created = Currency.objects.get_or_create(
                currencyName="NGN",
                defaults={}
            )
            if created:
                self.stdout.write("Created Currency NGN.")
            else:
                self.stdout.write(f"Using existing Currency NGN (id={ngn.id}).")

            # Update all products to use NGN
            updated = Product.objects.exclude(currency_id=ngn.id).update(currency=ngn)
            # Set null product currencies to NGN
            null_count = Product.objects.filter(currency__isnull=True).update(currency=ngn)
            total_products = Product.objects.count()
            self.stdout.write(self.style.SUCCESS(
                f"Products updated to NGN: {updated + null_count}. Total products: {total_products}."
            ))

            # Ensure any Currency row that was AED (or else) is now NGN so list/API returns NGN
            other = Currency.objects.exclude(currencyName="NGN")
            count_other = other.count()
            for c in other:
                c.currencyName = "NGN"
                c.save()
            if count_other > 0:
                self.stdout.write(self.style.SUCCESS(f"Updated {count_other} other Currency row(s) to NGN."))
