"""
Delete all direct-booking artisan hire jobs and recreate a clean demo dataset.

Usage:
  python manage.py reset_artisan_hire_demo
  python manage.py reset_artisan_hire_demo --no-input
"""
from datetime import time as time_type, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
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

AC_SKILL_NAME = 'AC Technician'

MILESTONE_SET_A = [
    {'title': 'Inspection & diagnosis', 'amount': Decimal('5000'), 'sort_order': 0},
    {'title': 'Repair & testing', 'amount': Decimal('20000'), 'sort_order': 1},
]
MILESTONE_SET_B = [
    {'title': 'Site visit', 'amount': Decimal('8000'), 'sort_order': 0},
    {'title': 'Installation labour', 'amount': Decimal('35000'), 'sort_order': 1},
    {'title': 'Final handover', 'amount': Decimal('7000'), 'sort_order': 2},
]


class Command(BaseCommand):
    help = 'Wipe direct-booking hire jobs and seed clear demo scenarios (incl. blsl).'

    def add_arguments(self, parser):
        parser.add_argument('--no-input', action='store_true', help='Skip confirmation prompt')

    def handle(self, *args, **options):
        count = Gig.objects.filter(is_direct_booking=True).count()
        if count and not options['no_input']:
            self.stdout.write(self.style.WARNING(
                f'This will DELETE {count} direct-booking hire job(s) and related quotes/chat.'
            ))
            confirm = input('Type yes to continue: ')
            if confirm.strip().lower() != 'yes':
                self.stdout.write('Aborted.')
                return

        with transaction.atomic():
            deleted, _ = Gig.objects.filter(is_direct_booking=True).delete()
            self.stdout.write(self.style.WARNING(f'Deleted {deleted} related row(s).'))

            from django.core.management import call_command
            call_command('seed_artisan_skills')

            currency = Currency.objects.filter(currencyName='NGN').first()
            if not currency:
                currency = Currency.objects.create(currencyName='NGN', currencySymbol='₦')

            ac_skill = ArtisanSkill.objects.filter(name=AC_SKILL_NAME).first()
            skills = list(ArtisanSkill.objects.all())
            if not ac_skill:
                self.stdout.write(self.style.ERROR(f'Skill "{AC_SKILL_NAME}" not found.'))
                return

            clients = self._ensure_clients(5)
            experts = self._ensure_experts(skills, 10)
            blsl = User.objects.filter(username='blsl').first()
            if not blsl:
                self.stdout.write(self.style.ERROR('User blsl not found — create account first.'))
                return

            profile, _ = ArtisanProfile.objects.get_or_create(
                user=blsl,
                defaults={'country': 'Nigeria', 'state': 'Lagos', 'city': 'Lagos', 'is_active': True},
            )
            profile.is_active = True
            profile.skills.add(ac_skill)
            profile.save()

            scheduled = timezone.now().date() + timedelta(days=7)
            created = 0

            # 1) Open job for blsl to send a fresh proposal (AC, no quotes yet)
            created += self._open_job(
                clients[0], ac_skill, currency, scheduled,
                '[Demo] Office AC not cooling — Ikeja',
                '2HP split unit blows warm air. Need diagnosis and repair.',
                'Lagos', 'Ikeja', proposals=[],
            )

            # 2) Another open AC job for blsl (no quotes)
            created += self._open_job(
                clients[1], ac_skill, currency, scheduled,
                '[Demo] AC gas refill — Lekki',
                'Residential split unit needs regas and leak check.',
                'Lagos', 'Lekki', proposals=[],
            )

            # 3) Open job with 3 proposals — demo_client_1 compares (different skill than AC)
            tile_skill = next((s for s in skills if s.id != ac_skill.id), skills[1 % len(skills)])
            created += self._open_job(
                clients[0], tile_skill, currency, scheduled,
                '[Demo] Bathroom tiles — Ikeja',
                'Retile bathroom floor, about 6 sqm.',
                'Lagos', 'Ikeja',
                proposals=[experts[0], experts[1], experts[2]],
                milestone_sets=[MILESTONE_SET_A, MILESTONE_SET_B, MILESTONE_SET_A],
            )

            # 4) blsl posts open job as client (others can propose)
            created += self._open_job(
                blsl, ac_skill, currency, scheduled,
                '[Demo] Home AC install — posted by blsl',
                'Need new 1.5HP split AC installed in bedroom.',
                'Lagos', 'Surulere', proposals=[],
            )

            # 5) Direct booking — expert must send proposal (no pre-filled quote)
            created += self._direct_job(
                clients[2], experts[3], skills[3 % len(skills)], currency, scheduled,
                '[Demo] Leaking sink — direct book',
                'Kitchen sink leaking under cabinet.',
                'Lagos', 'Yaba',
                with_quote=False,
            )

            # 6) Direct booking with pending proposal from assigned expert
            created += self._direct_job(
                clients[3], experts[4], skills[4 % len(skills)], currency, scheduled,
                '[Demo] Ceiling fan wiring — direct book',
                'Install and wire ceiling fan in living room.',
                'Lagos', 'Ikeja',
                with_quote=True,
            )

        self.stdout.write(self.style.SUCCESS(f'\nCreated {created} demo hire jobs.'))
        self.stdout.write('Clients: demo_client_1..5 / DemoPass123!')
        self.stdout.write('Experts: demo_artisan_1..10 / DemoPass123!')
        self.stdout.write('blsl: AC Technician — browse open jobs #1-2 to send proposals; job #4 is yours as client.')

    def _open_job(self, client, skill, currency, scheduled, title, desc, state, area, proposals, milestone_sets=None):
        gig = Gig.objects.create(
            listing_type='hire',
            title=title,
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
            location_address=f'Demo address, {area}',
            scheduled_date=scheduled,
            scheduled_time=time_type(10, 0),
        )
        sets = milestone_sets or [MILESTONE_SET_A, MILESTONE_SET_B, MILESTONE_SET_A]
        for j, profile in enumerate(proposals):
            expert = profile.user
            profile.skills.add(skill)
            quote = ArtisanQuote.objects.create(
                gig=gig,
                expert=expert,
                quote_type='job',
                amount=Decimal('0'),
                message=f'Proposal from {expert.username}',
                status='pending',
                expires_at=timezone.now() + timedelta(days=7),
            )
            _create_quote_milestones(quote, sets[j % len(sets)])
        self.stdout.write(self.style.SUCCESS(
            f'  + OPEN {title} | client={client.username} | proposals={len(proposals)}'
        ))
        return 1

    def _direct_job(self, client, expert_profile, skill, currency, scheduled, title, desc, state, area, with_quote):
        expert = expert_profile.user
        expert_profile.skills.add(skill)
        gig = Gig.objects.create(
            listing_type='hire',
            title=title,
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
            location_address=f'Demo address, {area}',
            scheduled_date=scheduled,
            scheduled_time=time_type(11, 0),
        )
        GigApplication.objects.create(
            gig=gig,
            freelancer=expert,
            proposal_message='Direct booking request.',
            proposed_price=Decimal('0'),
            estimated_delivery_time='As scheduled',
            status='pending',
        )
        if with_quote:
            quote = ArtisanQuote.objects.create(
                gig=gig,
                expert=expert,
                quote_type='job',
                amount=Decimal('0'),
                message=f'Quote from {expert.username}',
                status='pending',
                expires_at=timezone.now() + timedelta(days=7),
            )
            _create_quote_milestones(quote, MILESTONE_SET_A)
        self.stdout.write(self.style.SUCCESS(
            f'  + DIRECT {title} | {client.username} → {expert.username} | quote={with_quote}'
        ))
        return 1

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
            user.set_password('DemoPass123!')
            user.save()
            clients.append(user)
        return clients

    def _ensure_experts(self, skills, n):
        import random
        from decimal import Decimal
        from network.models import ServiceProfile
        from network.management.commands.seed_artisan_jobs import NIGERIA_LOCATIONS

        profiles = []
        for i in range(n):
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
            profile.is_active = True
            profile.skills.add(skill)
            profile.save()
            ServiceProfile.objects.get_or_create(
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
