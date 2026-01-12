"""
Management command to populate existing products with default address values
"""
from django.core.management.base import BaseCommand
from django.db import models
from network.models import Product


class Command(BaseCommand):
    help = 'Populate existing products with default address values (Nigeria, Ikeja, 1 Denro Estate)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without actually updating',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        # Default values
        defaults = {
            'country': 'Nigeria',
            'city': 'Ikeja',
            'state': 'LAGOS',  # Default state
            'address_line1': '1, Denro Estate',
            'address_line2': None,
            'postal_code': None,
        }
        
        # Find products that need updating
        # Update products that are missing or have empty address fields
        products_to_update = Product.objects.filter(
            models.Q(country__isnull=True) | models.Q(country='') |
            models.Q(city__isnull=True) | models.Q(city='') |
            models.Q(address_line1__isnull=True) | models.Q(address_line1='')
        )
        
        count = products_to_update.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('No products need updating. All products already have address values.'))
            return
        
        self.stdout.write(f'Found {count} product(s) that need address values populated.')
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN - No changes will be made'))
            for product in products_to_update[:10]:  # Show first 10
                self.stdout.write(f'  - {product.title} (ID: {product.id})')
                self.stdout.write(f'    Current: country={product.country or "None"}, city={product.city or "None"}, address={product.address_line1 or "None"}')
                self.stdout.write(f'    Would set: {defaults}')
            if count > 10:
                self.stdout.write(f'  ... and {count - 10} more')
            return
        
        # Actually update the products
        updated = 0
        for product in products_to_update:
            updated_fields = []
            
            if not product.country or product.country == '':
                product.country = defaults['country']
                updated_fields.append('country')
            
            if not product.city or product.city == '':
                product.city = defaults['city']
                updated_fields.append('city')
            
            if not product.address_line1 or product.address_line1 == '':
                product.address_line1 = defaults['address_line1']
                updated_fields.append('address_line1')
            
            if not product.state:
                product.state = defaults['state']
                updated_fields.append('state')
            
            if product.address_line2 is None:
                product.address_line2 = defaults['address_line2']
                updated_fields.append('address_line2')
            
            if product.postal_code is None:
                product.postal_code = defaults['postal_code']
                updated_fields.append('postal_code')
            
            if updated_fields:
                product.save(update_fields=updated_fields)
                updated += 1
                self.stdout.write(f'Updated {product.title} (ID: {product.id}): {", ".join(updated_fields)}')
        
        self.stdout.write(self.style.SUCCESS(f'Successfully updated {updated} product(s) with default address values.'))

