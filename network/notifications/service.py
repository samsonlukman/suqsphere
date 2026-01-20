from django.apps import apps
from network.models import Notification, DeviceToken
from network.notifications.utils import send_push  # ✅ Ensure this is your Expo push utility


class NotificationService:
    @staticmethod
    def create(recipient, sender=None, notification_type='system', message='', metadata=None):
        """
        Create a notification and send a push to all recipient devices.
        """
        if not recipient:
            print("⚠️ Notification not sent — recipient missing.")
            return None

        if recipient == sender:
            print("ℹ️ Skipping self-notification.")
            return None

        metadata = metadata or {}

        # ✅ Create and save notification
        notification = Notification.objects.create(
            recipient=recipient,
            sender=sender,
            notification_type=notification_type,
            message=message,
            metadata=metadata
        )

        sender_name = sender.username if sender else "System"
        print(f"🔔 Notification created: {notification_type} -> {recipient.username} (from: {sender_name})")
        print(f"   Message: {message}")

        # 🔔 Send push notifications to all devices of the recipient
        device_tokens = DeviceToken.objects.filter(user=recipient)
        if not device_tokens.exists():
            print(f"ℹ️ No device tokens found for user {recipient.username}.")
            return notification

        print(f"📱 Sending push to {device_tokens.count()} device(s) for {recipient.username}")
        for dt in device_tokens:
            try:
                send_push(
                    token=dt.token,
                    title=f"📢 New {notification_type.capitalize()}!",
                    message=message,
                    # Include all metadata so the mobile app can deep-link to the right screen
                    # (e.g. conversation_id, reel_id, comment_id, parent_comment_id, etc.)
                    data={
                        "notification_id": notification.id,
                        "type": notification_type,
                        "sender_id": sender.id if sender else None,
                        **metadata,
                    },
                )
                print(f"✅ Push sent to {recipient.username} ({dt.token[:20]}...)")
            except Exception as e:
                print(f"❌ Error sending push to {recipient.username}: {e}")

        return notification
