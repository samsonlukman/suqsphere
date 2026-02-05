from django.apps import apps
from django.conf import settings
from network.models import Notification, DeviceToken
from network.notifications.utils import send_push  # ✅ Ensure this is your Expo push utility


def _base_url():
    return getattr(settings, 'FRONTEND_URL', None) or getattr(settings, 'API_BASE_URL', None) or 'https://suqsphere.com'


def _sender_profile_pic_url(sender):
    if not sender or not getattr(sender, 'profile_pics', None):
        return None
    url = sender.profile_pics.url
    if url.startswith('http'):
        return url
    return _base_url().rstrip('/') + (url if url.startswith('/') else '/' + url)


class NotificationService:
    @staticmethod
    def create(recipient, sender=None, notification_type='system', message='', metadata=None, push_extra=None):
        """
        Create a notification and send a push to all recipient devices.
        push_extra: optional dict merged into push data (e.g. product_name, product_image_url, target_username).
        """
        if not recipient:
            print("⚠️ Notification not sent — recipient missing.")
            return None

        if recipient == sender:
            print("ℹ️ Skipping self-notification.")
            return None

        metadata = metadata or {}
        push_extra = push_extra or {}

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

        # Build push data with sender info and optional target/product for in-app top popup
        data = {
            "notification_id": notification.id,
            "type": notification_type,
            "sender_id": sender.id if sender else None,
            "sender_username": sender.username if sender else None,
            "sender_profile_pic_url": _sender_profile_pic_url(sender),
            **metadata,
            **push_extra,
        }

        print(f"📱 Sending push to {device_tokens.count()} device(s) for {recipient.username}")
        for dt in device_tokens:
            try:
                send_push(
                    token=dt.token,
                    title=f"📢 New {notification_type.replace('_', ' ').title()}!",
                    message=message,
                    data=data,
                )
                print(f"✅ Push sent to {recipient.username} ({dt.token[:20]}...)")
            except Exception as e:
                print(f"❌ Error sending push to {recipient.username}: {e}")

        return notification
