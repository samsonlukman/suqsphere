"""
Seed new-flow artisan jobs using demo_client_* and demo_artisan_* accounts.

Usage:
  python manage.py seed_demo_hire_jobs
  python manage.py seed_demo_hire_jobs --force
"""
from datetime import time as time_type, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from network.api.hire_shared import _create_quote_milestones
from network.models import (
    ArtisanProfile,
    ArtisanQuote,
    ArtisanSkill,
    Currency,
    Gig,
    GigApplication,
)

User = get_user_model()

OPEN_JOBS = [
    ('Fix bathroom tiles', 'Bathroom floor tiles cracked. Need retiling about 6 sqm.', 'Lagos', 'Ikeja'),
    ('Office AC installation', 'Need 2HP split unit installed in small office.', 'Abuja', 'Garki'),
    ('Car brake pad replacement', 'Toyota Corolla front brake pads worn.', 'Lagos', 'Surulere'),
    ('Kitchen cabinet repair', 'Hinges loose and one shelf needs reinforcement.', 'Rivers', 'Port Harcourt'),
    ('Phone battery replacement', 'iPhone battery drains fast. Need replacement.', 'Oyo', 'Ibadan'),
]

DIRECT_JOBS = [
    ('Leaking kitchen sink', 'Water pooling under sink cabinet.', 'Lagos', 'Lekki'),
    ('Ceiling fan installation', 'Living room ceiling fan needs wiring and mount.', 'Lagos', 'Ikeja'),
    ('Generator servicing', '5kVA generator due for routine service.', 'Abuja', 'Wuse'),
    ('Laptop screen flicker', 'Dell laptop screen flickers on startup.', 'Lagos', 'Surulere'),
    ('Wall painting — 2 rooms', 'Interior paint for bedroom and study.', 'Enugu', 'Enugu'),
]

MILESTONE_SETS = [
    [
        {'title': 'Inspection & materials', 'amount': Decimal('8000'), 'sort_order': 0},
        {'title': 'Labour & completion', 'amount': Decimal('22000'), 'sort_order': 1},
    ],
    [
        {'title': 'Diagnosis visit', 'amount': Decimal('5000'), 'sort_order': 0},
        {'title': 'Repair work', 'amount': Decimal('18000'), 'sort_order': 1},
        {'title': 'Final testing', 'amount': Decimal('7000'), 'sort_order': 2},
    ],
]


class Command(BaseCommand):
    help = 'Create open jobs and direct bookings with milestone proposals for demo accounts.'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Create even if demo hire jobs exist')

    def handle(self, *args, **options):
        if not options['force'] and Gig.objects.filter(title__startswith='[Demo Hire]').exists():
            n = Gig.objects.filter(title__startswith='[Demo Hire]').count()
            self.stdout.write(self.style.WARNING(f'{n} demo hire jobs already exist. Use --force to add more.'))
            return

        from django.core.management import call_command
        call_command('seed_artisan_skills')

        currency = Currency.objects.filter(currencyName='NGN').first()
        if not currency:
            currency = Currency.objects.create(currencyName='NGN', currencySymbol='₦')

        skills = list(ArtisanSkill.objects.all())
        if not skills:
            self.stdout.write(self.style.ERROR('No artisan skills found.'))
            return

        clients = self._ensure_clients(5)
        experts = self._ensure_experts(skills, 10)
        if not clients or not experts:
            self.stdout.write(self.style.ERROR('Could not set up demo users.'))
            return

        created = 0
        scheduled = timezone.now().date() + timedelta(days=5)

        for i, (title, desc, state, area) in enumerate(OPEN_JOBS):
            client = clients[i % len(clients)]
            skill = skills[i % len(skills)]
            full_title = f'[Demo Hire] {title} — {area}'

            if Gig.objects.filter(title=full_title, client=client).exists():
                continue

            gig = Gig.objects.create(
                listing_type='hire',
                title=full_title,
                description=desc,
                required_skills=skill.name,
                client=client,
                budget=Decimal('0'),
                currency=currency,
                deadline=timezone.now() + timedelta(days=14),
                status='open',
                is_direct_booking=True,
                is_open_job=True,
                artisan_skill=skill,
                location_state=state,
                location_city=state,
                location_area=area,
                location_address=f'{i + 1} Demo Street, {area}',
                scheduled_date=scheduled,
                scheduled_time=time_type(10 + (i % 6), 0),
            )

            quote_experts = [experts[(i + j) % len(experts)] for j in range(3)]
            for j, profile in enumerate(quote_experts):
                expert = profile.user
                if skill not in profile.skills.all():
                    profile.skills.add(skill)
                milestones = MILESTONE_SETS[(i + j) % len(MILESTONE_SETS)]
                quote = ArtisanQuote.objects.create(
                    gig=gig,
                    expert=expert,
                    quote_type='job',
                    amount=Decimal('0'),
                    message=f'Demo proposal from {expert.username} — happy to help in {area}.',
                    status='pending',
                    expires_at=timezone.now() + timedelta(days=7),
                )
                _create_quote_milestones(quote, milestones)

            created += 1
            self.stdout.write(self.style.SUCCESS(
                f'  + OPEN {full_title} | {client.username} | {len(quote_experts)} proposals'
            ))

        # Accept one proposal on first open job for awaiting_payment demo
        first_open = Gig.objects.filter(title__startswith='[Demo Hire]', is_open_job=True).order_by('id').first()
        if first_open:
            quote = first_open.artisan_quotes.filter(status='pending').first()
            if quote:
                first_open.artisan_quotes.filter(status='pending').exclude(pk=quote.pk).update(status='superseded')
                quote.status = 'accepted'
                quote.accepted_at = timezone.now()
                quote.save(update_fields=['status', 'accepted_at', 'updated_at'])
                first_open.accepted_quote = quote
                first_open.agreed_price = quote.amount
                first_open.selected_freelancer = quote.expert
                first_open.save(update_fields=['accepted_quote', 'agreed_price', 'selected_freelancer', 'updated_at'])
                self.stdout.write(self.style.SUCCESS(
                    f'  ✓ Accepted proposal on job #{first_open.id} → awaiting_payment'
                ))

        for i, (title, desc, state, area) in enumerate(DIRECT_JOBS):
            client = clients[i % len(clients)]
            profile = experts[i % len(experts)]
            expert = profile.user
            skill = skills[i % len(skills)]
            if skill not in profile.skills.all():
                profile.skills.add(skill)

            full_title = f'[Demo Hire] {title} — {area}'
            if Gig.objects.filter(title=full_title, client=client).exists():
                continue

            gig = Gig.objects.create(
                listing_type='hire',
                title=full_title,
                description=desc,
                required_skills=skill.name,
                client=client,
                budget=Decimal('0'),
                currency=currency,
                deadline=timezone.now() + timedelta(days=10),
                status='open',
                is_direct_booking=True,
                is_open_job=False,
                artisan_skill=skill,
                selected_freelancer=expert,
                location_state=state,
                location_city=state,
                location_area=area,
                location_address=f'{i + 20} Demo Street, {area}',
                scheduled_date=scheduled,
                scheduled_time=time_type(9 + (i % 7), 30),
            )

            GigApplication.objects.create(
                gig=gig,
                freelancer=expert,
                proposal_message='Direct booking — demo hire job.',
                proposed_price=Decimal('0'),
                estimated_delivery_time='As scheduled',
                status='pending',
            )

            if i < 3:
                quote = ArtisanQuote.objects.create(
                    gig=gig,
                    expert=expert,
                    quote_type='job',
                    amount=Decimal('0'),
                    message=f'Milestone quote from {expert.username}.',
                    status='pending',
                    expires_at=timezone.now() + timedelta(days=7),
                )
                _create_quote_milestones(quote, MILESTONE_SETS[i % len(MILESTONE_SETS)])

            created += 1
            self.stdout.write(self.style.SUCCESS(
                f'  + DIRECT {full_title} | {client.username} → {expert.username}'
            ))

        self.stdout.write(self.style.SUCCESS(f'\nCreated {created} demo hire jobs.'))
        self.stdout.write('Demo logins: demo_client_1..5 / demo_artisan_1..10 — password DemoPass123!')

    def _ensure_clients(self, n):
        clients = []
        for i in range(n):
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
        from network.management.commands.seed_artisan_jobs import Command as SeedCmd
        seed = SeedCmd()
        seed.stdout = self.stdout
        return seed._ensure_experts(skills, n)
