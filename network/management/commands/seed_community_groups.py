"""Create sample group categories and 10 community groups (for demos / staging)."""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from network.models import Group, GroupCategory

User = get_user_model()

CATEGORIES = [
    'Business',
    'Technology',
    'Lifestyle',
    'Faith & Community',
    'Sports',
    'Education',
    'Creative',
    'Local',
    'Health',
    'Entertainment',
]

GROUPS = [
    ('Lagos Entrepreneurs Hub', 'Business', 'Network, deals, and support for small business owners in Lagos.'),
    ('Tech Builders NG', 'Technology', 'Developers, designers, and product people sharing builds and jobs.'),
    ('SuqSphere Deals & Tips', 'Lifestyle', 'Shopping tips, honest reviews, and marketplace updates.'),
    ('Community Care Circle', 'Faith & Community', 'Kindness, charity drives, and neighbourhood help.'),
    ('Weekend Football Fans', 'Sports', 'Match talk, local games, and fan meetups.'),
    ('Study & Skills Exchange', 'Education', 'Study groups, courses, and skill swaps.'),
    ('Creators Collective', 'Creative', 'Art, music, content, and collaboration.'),
    ('Your City Noticeboard', 'Local', 'What’s on nearby — events, services, and lost & found.'),
    ('Wellness Together', 'Health', 'Fitness, nutrition, and mental wellness support.'),
    ('Music & Vibes', 'Entertainment', 'Playlists, events, and artist shout-outs.'),
]


class Command(BaseCommand):
    help = 'Seeds GroupCategory rows and 10 Group records (idempotent by group name).'

    def handle(self, *args, **options):
        for name in CATEGORIES:
            GroupCategory.objects.get_or_create(name=name)

        owner = User.objects.filter(is_superuser=True).order_by('id').first() or User.objects.order_by('id').first()
        if not owner:
            self.stderr.write('No users in database; create a user first.')
            return

        created_n = 0
        for group_name, cat_name, desc in GROUPS:
            if Group.objects.filter(name=group_name).exists():
                continue
            cat = GroupCategory.objects.filter(name=cat_name).first()
            g = Group.objects.create(
                name=group_name,
                description=desc,
                creator=owner,
                category=cat,
            )
            g.members.add(owner)
            g.save()
            created_n += 1

        self.stdout.write(self.style.SUCCESS(f'Seeded categories; created {created_n} new groups (skipped existing names).'))
