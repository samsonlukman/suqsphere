"""
Management command to create 10 sample users (password: network) and posts for each.
Usage: python manage.py create_sample_users_posts
"""
from django.core.management.base import BaseCommand
from network.models import User, Post


# 10 users: first_name, last_name, username (unique)
SAMPLE_USERS = [
    {"first_name": "Amina", "last_name": "Okafor", "username": "amina_okafor"},
    {"first_name": "Chidi", "last_name": "Nwosu", "username": "chidi_nwosu"},
    {"first_name": "Fatima", "last_name": "Ibrahim", "username": "fatima_ibrahim"},
    {"first_name": "Emeka", "last_name": "Okoli", "username": "emeka_okoli"},
    {"first_name": "Ngozi", "last_name": "Eze", "username": "ngozi_eze"},
    {"first_name": "Tunde", "last_name": "Adeyemi", "username": "tunde_adeyemi"},
    {"first_name": "Blessing", "last_name": "Uche", "username": "blessing_uche"},
    {"first_name": "Ibrahim", "last_name": "Suleiman", "username": "ibrahim_suleiman"},
    {"first_name": "Chioma", "last_name": "Nnamdi", "username": "chioma_nnamdi"},
    {"first_name": "Oluwaseun", "last_name": "Bakare", "username": "oluwaseun_bakare"},
]

# Sample post contents (will be assigned to users)
SAMPLE_POSTS = [
    "Just joined SuqSphere. Looking forward to connecting with everyone!",
    "Great marketplace for buying and selling. Already found some amazing deals.",
    "Anyone know good spots for tech meetups in Lagos?",
    "Sharing a few tips on starting a small business. Will post more soon.",
    "Happy to help with web design gigs. DM me if you need a site.",
    "Supporting local artisans. Check out the marketplace!",
    "Weekend vibes. What are you all up to?",
    "New to the community. Say hi!",
    "Just listed some items. Link in bio.",
    "Thanks to everyone who supported my campaign. You're the best!",
    "Reminder: always verify before you pay. Stay safe on the app.",
    "Who else is excited for the new features?",
    "Shoutout to the SuqSphere team for building something useful.",
    "If you're in Abuja, drop a comment. Let's connect.",
    "Selling handmade crafts. DM for prices.",
]


class Command(BaseCommand):
    help = "Create 10 sample users (password: network) and posts for each"

    def handle(self, *args, **options):
        password = "network"
        created_users = []
        created_posts_count = 0

        for data in SAMPLE_USERS:
            user, created = User.objects.get_or_create(
                username=data["username"],
                defaults={
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "email": f"{data['username']}@example.com",
                    "is_staff": False,
                    "is_superuser": False,
                    "is_active": True,
                },
            )
            user.set_password(password)
            user.first_name = data["first_name"]
            user.last_name = data["last_name"]
            user.save()
            created_users.append(user)
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f"  Created user: {user.username} ({user.get_full_name()})")
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f"  Updated user: {user.username} ({user.get_full_name()})")
                )

        # Create posts: 3 posts per user
        for i, user in enumerate(created_users):
            start = (i * 2) % len(SAMPLE_POSTS)
            for j in range(3):
                content = SAMPLE_POSTS[(start + j) % len(SAMPLE_POSTS)]
                Post.objects.create(user=user, postContent=content, pinned=False)
                created_posts_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"\nDone. {len(created_users)} users (password: network), {created_posts_count} posts created/ensured."
            )
        )
