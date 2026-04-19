"""
Send a one-off system notification to all active users (push to registered device tokens).
Usage on production: python manage.py send_broadcast_notification
"""
from django.core.management.base import BaseCommand
from network.models import User
from network.notifications.service import NotificationService


BROADCAST_MESSAGE = (
    "SuqSphere now has Groups — join communities you care about. "
    "You can post the services you offer in Gigs: open Services from the home toolbar."
)


class Command(BaseCommand):
    help = "Send a system notification to all active users"

    def handle(self, *args, **options):
        users = User.objects.filter(is_active=True)
        total = users.count()
        self.stdout.write(f"Sending notification to {total} user(s)...")
        sent = 0
        for user in users:
            try:
                NotificationService.create(
                    recipient=user,
                    sender=None,
                    notification_type="system",
                    message=BROADCAST_MESSAGE,
                    url="feed",
                    metadata={"broadcast": True},
                )
                sent += 1
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"Skip {user.username}: {e}"))
        self.stdout.write(self.style.SUCCESS(f"Done. Sent to {sent}/{total} users."))
