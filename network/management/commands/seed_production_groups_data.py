"""
Ensure group categories (20, no music-related labels) and five starter groups for the suqsphere user.

Safe to run multiple times: categories use get_or_create; groups skip if the same name already exists.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from network.models import Group, GroupCategory

User = get_user_model()

# Twenty categories — intentionally excludes music/concerts/DJ-style labels.
CATEGORIES = [
    'Business',
    'Technology & Digital',
    'Lifestyle',
    'Faith & Community',
    'Sports & Fitness',
    'Education & Learning',
    'Arts & Design',
    'Local & Neighborhood',
    'Health & Wellness',
    'Food & Cooking',
    'Travel',
    'Books & Literature',
    'Career & Networking',
    'Family & Parenting',
    'Environment & Sustainability',
    'Real Estate',
    'Fashion & Beauty',
    'Gaming',
    'Science & Innovation',
    'Volunteering & Social Good',
]

# Five groups owned by suqsphere (category name must match one of CATEGORIES above).
GROUPS = [
    (
        'SuqSphere Community Hub',
        'Business',
        'Official space for announcements, feedback, and meeting other SuqSphere members.',
    ),
    (
        'Buyers & Sellers Circle',
        'Lifestyle',
        'Tips for safer trades, product questions, and marketplace best practices.',
    ),
    (
        'Nigeria Small Business Network',
        'Career & Networking',
        'Founders and teams sharing growth ideas, suppliers, and local opportunities.',
    ),
    (
        'Honest Reviews & Tips',
        'Lifestyle',
        'Share experiences with sellers and services — keep it respectful and useful.',
    ),
    (
        'Local Services Near You',
        'Local & Neighborhood',
        'Find or recommend artisans, deliveries, repairs, and neighbourhood help.',
    ),
]


class Command(BaseCommand):
    help = (
        'Creates 20 group categories (no music-themed names) and 5 groups for user suqsphere '
        'if missing (idempotent).'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            default='suqsphere',
            help='Group creator and member (default: suqsphere)',
        )

    def handle(self, *args, **options):
        username = (options['username'] or 'suqsphere').strip()
        user = User.objects.filter(username__iexact=username).first()
        if not user:
            self.stderr.write(self.style.ERROR(f'User with username "{username}" not found.'))
            return

        cat_created = 0
        for name in CATEGORIES:
            _, created = GroupCategory.objects.get_or_create(name=name)
            if created:
                cat_created += 1

        group_created = 0
        for group_name, cat_name, desc in GROUPS:
            if Group.objects.filter(name=group_name).exists():
                continue
            cat = GroupCategory.objects.filter(name=cat_name).first()
            g = Group.objects.create(
                name=group_name,
                description=desc,
                creator=user,
                category=cat,
            )
            g.members.add(user)
            g.save()
            group_created += 1

        total_cats = GroupCategory.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f'Categories: {cat_created} new rows created this run '
                f'({total_cats} total in DB). Groups: {group_created} new (skipped existing names).'
            )
        )
