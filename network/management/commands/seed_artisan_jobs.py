"""
Seed direct-booking artisan jobs (handy-pros style) for demos and testing.

Usage:
  python manage.py seed_artisan_jobs
  python manage.py seed_artisan_jobs --count 20
  python manage.py seed_artisan_jobs --force  # create even if seed jobs already exist
"""
from datetime import time as time_type, timedelta
from decimal import Decimal
import random

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone

from network.models import (
    ArtisanProfile,
    ArtisanSkill,
    Currency,
    Gig,
    GigApplication,
    ServiceProfile,
)

User = get_user_model()

NIGERIA_LOCATIONS = [
    ('Lagos', 'Ikeja', Decimal('6.6018'), Decimal('3.3515')),
    ('Lagos', 'Lekki', Decimal('6.4474'), Decimal('3.5562')),
    ('Lagos', 'Surulere', Decimal('6.4969'), Decimal('3.3539')),
    ('Abuja', 'Garki', Decimal('9.0765'), Decimal('7.3986')),
    ('Abuja', 'Wuse', Decimal('9.0820'), Decimal('7.4914')),
    ('Rivers', 'Port Harcourt', Decimal('4.8156'), Decimal('7.0498')),
    ('Oyo', 'Ibadan', Decimal('7.3775'), Decimal('3.9470')),
    ('Kano', 'Kano', Decimal('12.0022'), Decimal('8.5920')),
    ('Edo', 'Benin City', Decimal('6.3350'), Decimal('5.6037')),
    ('Enugu', 'Enugu', Decimal('6.4584'), Decimal('7.5464')),
]

JOB_TEMPLATES = [
    ('Fix kitchen sink leak', 'Water dripping under the sink. Need plumber to diagnose and repair pipes.'),
    ('Install ceiling fan', 'New ceiling fan purchased. Need safe electrical installation in living room.'),
    ('Car AC not cooling', 'Vehicle AC blows warm air. Need diagnosis and regas or repair.'),
    ('Repair wooden kitchen cabinet', 'Cabinet door hinge broken and shelf needs reinforcement.'),
    ('Generator weekly service', '10kVA generator due for routine servicing and oil change.'),
    ('Paint two-bedroom apartment', 'Interior painting for sitting room and two bedrooms. Paint supplied.'),
    ('Phone screen replacement', 'Samsung screen cracked. Need original or quality replacement screen.'),
    ('Laptop not booting', 'HP laptop powers on but stuck on logo. Need computer technician.'),
    ('Wall tiling in bathroom', 'Remove old tiles and install new floor and wall tiles (about 8 sqm).'),
    ('POP ceiling repair', 'Living room POP ceiling has cracks and needs patch and repaint.'),
    ('Install aluminium windows', 'Need two sliding aluminium windows fitted in bedroom.'),
    ('Tailor agbada for event', 'Custom measurement and sewing of agbada for wedding next month.'),
    ('Puncture repair and alignment', 'Front tyre puncture plus wheel alignment check.'),
    ('Electrical wiring for shop', 'New shop outlet needs wiring for lights, sockets, and meter.'),
    ('Mason block work extension', 'Small extension wall — about 12 feet. Blocks and cement on site.'),
    ('Deep clean before move-in', '3-bedroom flat needs thorough cleaning before moving in.'),
    ('Weld security door frame', 'Metal door frame needs welding reinforcement and hinge fix.'),
    ('Install split AC unit', '1.5HP split unit purchased. Need installation with bracket and piping.'),
    ('Fix toilet flush mechanism', 'Toilet runs continuously. Replace flush kit and check cistern.'),
    ('Furniture assembly', 'IKEA-style wardrobe and bed frame need assembly in master bedroom.'),
]

STATUSES = [
    ('open', False),
    ('open', True),
    ('in_progress', True),
    ('completed', True),
    ('cancelled', False),
]


class Command(BaseCommand):
    help = 'Create sample direct-booking artisan jobs (is_direct_booking=True).'

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=20, help='Number of jobs to create (default 20)')
        parser.add_argument(
            '--force',
            action='store_true',
            help='Create jobs even when seed artisan jobs already exist',
        )

    def handle(self, *args, **options):
        count = max(1, options['count'])
        if not options['force'] and Gig.objects.filter(
            is_direct_booking=True,
            title__startswith='[Demo]',
        ).exists():
            existing = Gig.objects.filter(is_direct_booking=True, title__startswith='[Demo]').count()
            self.stdout.write(self.style.WARNING(
                f'{existing} demo artisan jobs already exist. Use --force to add more.'
            ))
            return

        self.stdout.write('Seeding artisan skills...')
        from django.core.management import call_command
        call_command('seed_artisan_skills')

        currency = Currency.objects.filter(currencyName='NGN').first()
        if not currency:
            currency = Currency.objects.create(currencyName='NGN', currencySymbol='₦')
        skills = list(ArtisanSkill.objects.all())
        if not skills:
            self.stdout.write(self.style.ERROR('No artisan skills found.'))
            return

        experts = self._ensure_experts(skills, min(10, count))
        clients = self._ensure_clients(min(5, count))
        if not experts or not clients:
            self.stdout.write(self.style.ERROR('Could not find or create users for seeding.'))
            return

        created = 0
        for i in range(count):
            template = JOB_TEMPLATES[i % len(JOB_TEMPLATES)]
            skill = skills[i % len(skills)]
            expert_profile = experts[i % len(experts)]
            expert = expert_profile.user
            client = clients[i % len(clients)]
            state, city, lat, lng = NIGERIA_LOCATIONS[i % len(NIGERIA_LOCATIONS)]
            status, funded = STATUSES[i % len(STATUSES)]

            if skill not in expert_profile.skills.all():
                expert_profile.skills.add(skill)

            title = f'[Demo] {template[0]} — {city}'
            if Gig.objects.filter(title=title, client=client).exists():
                continue

            scheduled = timezone.now().date() + timedelta(days=3 + (i % 14))
            budget = Decimal(str(15000 + (i * 2750) % 85000))
            deadline = timezone.now() + timedelta(days=7 + (i % 21))

            gig = Gig.objects.create(
                listing_type='hire',
                title=title,
                description=template[1],
                required_skills=skill.name,
                client=client,
                budget=budget,
                currency=currency,
                deadline=deadline,
                status='completed' if status == 'completed' else (
                    'cancelled' if status == 'cancelled' else status
                ),
                is_direct_booking=True,
                artisan_skill=skill,
                selected_freelancer=expert,
                location_state=state,
                location_city=city,
                location_area=city,
                location_address=f'{i + 1} Demo Street, {city}',
                scheduled_date=scheduled,
                scheduled_time=time_type(9 + (i % 8), 0),
                is_funded=funded,
                funded_at=timezone.now() - timedelta(days=i % 5) if funded else None,
            )

            app = GigApplication.objects.create(
                gig=gig,
                freelancer=expert,
                proposal_message='Direct booking — demo seed job.',
                proposed_price=budget,
                estimated_delivery_time='As scheduled',
                status='accepted' if status in ('in_progress', 'completed') else (
                    'rejected' if status == 'cancelled' else 'pending'
                ),
            )
            gig.selected_application = app
            gig.save(update_fields=['selected_application'])

            created += 1
            self.stdout.write(self.style.SUCCESS(
                f'  + {title} | {client.username} → {expert.username} | {status}'
            ))

        self.stdout.write(self.style.SUCCESS(f'\nCreated {created} artisan demo jobs.'))

    def _ensure_clients(self, n):
        clients = list(
            User.objects.filter(is_active=True, artisan_profile__isnull=True)
            .exclude(username__startswith='demo_artisan_')[:n]
        )
        if len(clients) >= n:
            return clients

        for i in range(n - len(clients)):
            username = f'demo_client_{i + 1}'
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@suqsphere.demo',
                    'first_name': 'Demo',
                    'last_name': f'Client {i + 1}',
                },
            )
            if created:
                user.set_password('DemoPass123!')
                user.save()
            clients.append(user)
        return clients

    def _ensure_experts(self, skills, n):
        profiles = list(
            ArtisanProfile.objects.filter(is_active=True)
            .select_related('user')
            .prefetch_related('skills')[:n]
        )
        if len(profiles) >= n:
            return profiles

        for i in range(n - len(profiles)):
            username = f'demo_artisan_{i + 1}'
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@suqsphere.demo',
                    'first_name': 'Demo',
                    'last_name': f'Expert {i + 1}',
                    'verified': i % 2 == 0,
                },
            )
            if created:
                user.set_password('DemoPass123!')
                user.save()

            state, city, lat, lng = NIGERIA_LOCATIONS[i % len(NIGERIA_LOCATIONS)]
            skill = skills[i % len(skills)]
            profile, _ = ArtisanProfile.objects.get_or_create(
                user=user,
                defaults={
                    'country': 'Nigeria',
                    'state': state,
                    'city': city,
                    'latitude': lat,
                    'longitude': lng,
                    'phone': f'+234800{i:07d}',
                    'skills_description': f'Experienced {skill.name.lower()} with 5+ years in {city}.',
                    'is_active': True,
                },
            )
            profile.skills.add(skill)
            if not profile.latitude:
                profile.latitude = lat
                profile.longitude = lng
                profile.save(update_fields=['latitude', 'longitude'])

            sp, _ = ServiceProfile.objects.get_or_create(
                user=user,
                defaults={
                    'bio': f'Professional {skill.name.lower()} serving {city} and nearby areas.',
                    'hourly_rate': Decimal(str(5000 + i * 500)),
                    'availability': 'available',
                    'completed_jobs_count': random.randint(3, 40),
                },
            )
            profiles.append(profile)

        return profiles
