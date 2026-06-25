"""
Send a one-off system notification to all active users (push to registered device tokens).

Usage on production:
  python manage.py send_broadcast_notification
  python manage.py send_broadcast_notification --dry-run
  python manage.py send_broadcast_notification --message "Custom body text"
"""
from django.core.management.base import BaseCommand
from network.models import User
from network.notifications.service import NotificationService
from network.notifications.utils import send_push as deliver_expo_push
from network.models import DeviceToken


DEFAULT_BROADCAST_MESSAGE = (
    "Stay connected on SuqSphere — open Settings and turn on notifications "
    "to get alerts for messages, orders, gigs, and groups."
)


class Command(BaseCommand):
    help = "Send a system notification to all active users"

    def add_arguments(self, parser):
        parser.add_argument(
            "--message",
            type=str,
            default=None,
            help="Notification body (default: prompt users to enable push in Settings).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print user/token counts only; do not send.",
        )
        parser.add_argument(
            "--resend-push",
            action="store_true",
            help="Send Expo push only (no new in-app notifications). Use after fixing push delivery.",
        )

    def handle(self, *args, **options):
        message = (options["message"] or "").strip() or DEFAULT_BROADCAST_MESSAGE
        dry_run = options["dry_run"]
        resend_push = options["resend_push"]
        users = User.objects.filter(is_active=True)
        total = users.count()
        with_tokens = sum(1 for u in users if u.device_tokens.exists())
        self.stdout.write(f"Active users: {total} ({with_tokens} with device token(s))")
        if dry_run:
            mode = "resend-push" if resend_push else "full"
            self.stdout.write(self.style.WARNING(f"Dry run ({mode}) — would send: {message!r}"))
            return
        if resend_push:
            self._resend_push_only(message, users)
            return
        self.stdout.write(f"Sending notification to {total} user(s)...")
        sent = 0
        for user in users:
            try:
                NotificationService.create(
                    recipient=user,
                    sender=None,
                    notification_type="system",
                    message=message,
                    url="feed",
                    metadata={"broadcast": True, "push_enable_prompt": True},
                )
                sent += 1
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"Skip {user.username}: {e}"))
        self.stdout.write(self.style.SUCCESS(f"Done. Sent to {sent}/{total} users."))

    def _resend_push_only(self, message, users):
        push_title = "New System!"
        data = {
            "type": "system",
            "url": "feed",
            "broadcast": True,
            "push_enable_prompt": True,
        }
        users_with_tokens = users.filter(device_tokens__isnull=False).distinct()
        total = users_with_tokens.count()
        self.stdout.write(f"Resending push to {total} user(s) with device token(s)...")
        sent = 0
        for user in users_with_tokens:
            for dt in DeviceToken.objects.filter(user=user):
                try:
                    deliver_expo_push(
                        token=dt.token,
                        title=push_title,
                        message=message,
                        data=data,
                    )
                    sent += 1
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"Push failed {user.username}: {e}"))
        self.stdout.write(self.style.SUCCESS(f"Done. Push attempts: {sent}."))
