"""
Management command to initialize service categories for production
Usage: python manage.py init_service_categories
"""
from django.core.management.base import BaseCommand
from network.models import ServiceCategory


class Command(BaseCommand):
    help = 'Initialize service categories for production'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Initializing service categories...'))

        # Define service categories for production
        categories_data = [
            {
                'name': 'Web Development',
                'description': 'Website and web application development',
                'icon': '🌐'
            },
            {
                'name': 'Mobile App Development',
                'description': 'iOS and Android app development',
                'icon': '📱'
            },
            {
                'name': 'Graphic Design',
                'description': 'Logo, branding, and graphic design',
                'icon': '🎨'
            },
            {
                'name': 'Content Writing',
                'description': 'Blog posts, articles, copywriting',
                'icon': '✍️'
            },
            {
                'name': 'Digital Marketing',
                'description': 'SEO, social media marketing, advertising',
                'icon': '📢'
            },
            {
                'name': 'Data Analysis',
                'description': 'Data processing, analytics, and visualization',
                'icon': '📊'
            },
            {
                'name': 'Video Editing',
                'description': 'Video production and editing services',
                'icon': '🎬'
            },
            {
                'name': 'Photography',
                'description': 'Professional photography services',
                'icon': '📷'
            },
            {
                'name': 'Business Consulting',
                'description': 'Business strategy and consulting services',
                'icon': '💼'
            },
            {
                'name': 'Translation',
                'description': 'Language translation and localization services',
                'icon': '🌍'
            },
            {
                'name': 'Virtual Assistance',
                'description': 'Administrative and virtual assistant services',
                'icon': '👥'
            },
            {
                'name': 'Other',
                'description': 'Other services not listed above',
                'icon': '🔧'
            },
        ]
        
        created_count = 0
        skipped_count = 0
        
        for cat_data in categories_data:
            category, created = ServiceCategory.objects.get_or_create(
                name=cat_data['name'],
                defaults={
                    'description': cat_data['description'],
                    'icon': cat_data.get('icon', '')
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f'✓ Created category: {cat_data["name"]}'))
            else:
                skipped_count += 1
                self.stdout.write(self.style.WARNING(f'⊘ Category already exists: {cat_data["name"]}'))
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n✅ Service categories initialization complete!\n'
                f'   Created: {created_count}\n'
                f'   Already existed: {skipped_count}\n'
                f'   Total categories: {ServiceCategory.objects.count()}'
            )
        )

