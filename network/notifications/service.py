from django.apps import apps
from django.conf import settings
from network.models import Notification, DeviceToken, Product
from network.notifications.utils import send_push as deliver_expo_push


def _base_url():
    return getattr(settings, 'FRONTEND_URL', None) or getattr(settings, 'API_BASE_URL', None) or 'https://suqsphere.com'


def _sender_profile_pic_url(sender):
    if not sender or not getattr(sender, 'profile_pics', None):
        return None
    url = sender.profile_pics.url
    if url.startswith('http'):
        return url
    return _base_url().rstrip('/') + (url if url.startswith('/') else '/' + url)


def _build_notification_url(notification_type, metadata):
    """Build deep-link path for in-app navigation (e.g. post/123, product/456)."""
    m = metadata or {}
    if notification_type in ('post', 'comment', 'reply', 'reaction', 'like', 'tag', 'mention'):
        post_id = m.get('post_id')
        if post_id is not None:
            return f"post/{post_id}"
    if notification_type in ('comment', 'reply', 'like') and m.get('reel_id') is not None:
        return f"reel/{m['reel_id']}"
    if notification_type in ('new_product', 'purchase'):
        pid = m.get('product_id')
        if pid is not None:
            return f"product/{pid}"
    if notification_type in ('friend_request', 'friend_request_accepted', 'follow'):
        uid = m.get('user_id')
        if uid is not None:
            return f"profile/{uid}"
    if notification_type in ('message', 'message_request', 'msg_request_accepted'):
        cid = m.get('conversation_id')
        if cid is not None:
            return f"conversation/{cid}"
    if notification_type == 'gig_application':
        gid = m.get('gig_id')
        if gid is not None:
            return f"gig/{gid}"
    if notification_type == 'gig_accepted':
        gid = m.get('gig_id')
        if gid is not None:
            return f"gig/{gid}"
    if notification_type == 'market_promo':
        return "market"
    if notification_type in ('group_join', 'group_post', 'group_removed'):
        gid = m.get('group_id')
        if gid is not None:
            return f"join-group/{gid}"
    if notification_type == 'purchase':
        oid = m.get('order_id')
        if oid is not None:
            return f"order/{oid}"
    return None


def _product_image_url(product_id):
    """Absolute URL of product's first image, or None."""
    try:
        product = Product.objects.filter(pk=product_id).prefetch_related('images').first()
        if not product:
            return None
        first_img = product.images.first()
        if not first_img or not first_img.image:
            return None
        url = first_img.image.url
        if url.startswith('http'):
            return url
        return _base_url().rstrip('/') + (url if url.startswith('/') else '/' + url)
    except Exception:
        return None


class NotificationService:
    @staticmethod
    def create(
        recipient,
        sender=None,
        notification_type='system',
        message='',
        metadata=None,
        push_extra=None,
        url=None,
        send_push=True,
    ):
        """
        Create a notification and send a push to all recipient devices.
        url: optional deep-link path (e.g. "post/123"). If not set, built from metadata.
        push_extra: optional dict merged into push data.
        """
        if not recipient:
            print("⚠️ Notification not sent — recipient missing.")
            return None

        if recipient == sender:
            print("ℹ️ Skipping self-notification.")
            return None

        metadata = metadata or {}
        push_extra = push_extra or {}
        deep_link = url if url is not None else _build_notification_url(notification_type, metadata)

        # ✅ Create and save notification (with url for deep linking)
        notification = Notification.objects.create(
            recipient=recipient,
            sender=sender,
            notification_type=notification_type,
            message=message,
            metadata=metadata,
            url=deep_link,
        )

        sender_name = sender.username if sender else "System"
        print(f"🔔 Notification created: {notification_type} -> {recipient.username} (from: {sender_name})")
        print(f"   Message: {message}")

        # 🔔 Send push notifications to all devices of the recipient
        device_tokens = DeviceToken.objects.filter(user=recipient)
        if not device_tokens.exists():
            print(f"ℹ️ No device tokens found for user {recipient.username}.")
            return notification

        # Image for push: sender profile pic (social), product image (new_product/purchase), else app logo
        pic_url = _sender_profile_pic_url(sender)
        if not pic_url and sender:
            pic_url = getattr(settings, 'DEFAULT_AVATAR_URL', None)
        product_id = metadata.get('product_id')
        if notification_type in ('new_product', 'purchase') and product_id is not None:
            push_image_url = _product_image_url(product_id)
        elif sender and pic_url:
            push_image_url = pic_url
        else:
            push_image_url = None

        data = {
            "notification_id": notification.id,
            "type": notification_type,
            "url": deep_link,
            "sender_id": sender.id if sender else None,
            "sender_username": sender.username if sender else None,
            "sender_profile_pic_url": pic_url,
            **metadata,
            **push_extra,
        }

        # Title without announcement emoji so notification shows app (SuqSphere) logo as icon
        if notification_type == 'market_promo':
            push_title = metadata.get('push_title') or 'SuqSphere Market'
        else:
            push_title = f"New {notification_type.replace('_', ' ').title()}!"
        if not send_push:
            return notification

        print(f"📱 Sending push to {device_tokens.count()} device(s) for {recipient.username}")
        print(f"[Notification payload] title={push_title!r} message={message!r} data={data}")
        for dt in device_tokens:
            try:
                deliver_expo_push(
                    token=dt.token,
                    title=push_title,
                    message=message,
                    data=data,
                    image_url=push_image_url,
                )
                print(f"✅ Push sent to {recipient.username} ({dt.token[:20]}...)")
            except Exception as e:
                print(f"❌ Error sending push to {recipient.username}: {e}")

        return notification
