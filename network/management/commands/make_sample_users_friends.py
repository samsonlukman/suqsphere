"""
Make all 10 sample users friends with each other (Friend model).
Creates Friend (follower, following) for every pair in both directions.
Usage: python manage.py make_sample_users_friends
"""
from django.core.management.base import BaseCommand
from network.models import User, Friend

SAMPLE_USERNAMES = [
    "amina_okafor", "chidi_nwosu", "fatima_ibrahim", "emeka_okoli", "ngozi_eze",
    "tunde_adeyemi", "blessing_uche", "ibrahim_suleiman", "chioma_nnamdi", "oluwaseun_bakare",
]


class Command(BaseCommand):
    help = "Make all 10 sample users friends with each other"

    def handle(self, *args, **options):
        users = list(User.objects.filter(username__in=SAMPLE_USERNAMES).order_by("id"))
        if len(users) < 2:
            self.stdout.write(
                self.style.WARNING("Need at least 2 sample users. Run create_sample_users_posts first.")
            )
            return

        created = 0
        for i, u1 in enumerate(users):
            for u2 in users[i + 1 :]:
                # Friend is directional; we want "friends" so add both directions
                _, c1 = Friend.objects.get_or_create(follower=u1, following=u2)
                _, c2 = Friend.objects.get_or_create(follower=u2, following=u1)
                if c1:
                    created += 1
                if c2:
                    created += 1

        self.stdout.write(
            self.style.SUCCESS(f"Done. All {len(users)} sample users are now friends. (Created {created} new Friend rows.)")
        )
