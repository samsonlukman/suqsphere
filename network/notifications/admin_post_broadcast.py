"""Push + in-app notifications when staff post to the main feed."""
import logging

from django.contrib.auth import get_user_model

from network.models import Post
from network.notifications.service import NotificationService

User = get_user_model()
logger = logging.getLogger(__name__)


def _post_preview(post: Post, max_len: int = 100) -> str:
    text = (post.postContent or "").strip()
    if not text:
        return ""
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def build_admin_post_message(admin_user, post: Post) -> str:
    preview = _post_preview(post)
    name = (admin_user.first_name or admin_user.username or "SuqSphere").strip()
    if preview:
        return f"{name}: {preview}"
    return f"{name} shared a new post."


def broadcast_admin_post_to_all_users(post_id: int, sender_id: int) -> dict:
    """
    Notify every active user (except the author) about an admin/staff post.
    Creates in-app notifications and Expo pushes for users with device tokens.
    """
    try:
        post = Post.objects.get(pk=post_id)
    except Post.DoesNotExist:
        logger.warning("Admin post broadcast skipped: post %s not found", post_id)
        return {"skipped": True, "reason": "post_not_found"}

    try:
        sender = User.objects.get(pk=sender_id)
    except User.DoesNotExist:
        logger.warning("Admin post broadcast skipped: sender %s not found", sender_id)
        return {"skipped": True, "reason": "sender_not_found"}

    if not (sender.is_staff or sender.is_superuser):
        return {"skipped": True, "reason": "not_staff"}

    message = build_admin_post_message(sender, post)
    recipients = User.objects.filter(is_active=True).exclude(pk=sender_id)
    total = recipients.count()
    sent = 0
    errors = 0

    logger.info(
        "Admin post broadcast: post=%s sender=%s recipients=%s",
        post_id,
        sender.username,
        total,
    )

    for user in recipients.iterator(chunk_size=200):
        try:
            NotificationService.create(
                recipient=user,
                sender=sender,
                notification_type="post",
                message=message,
                metadata={"post_id": post.id, "admin_broadcast": True},
            )
            sent += 1
        except Exception:
            errors += 1
            logger.exception(
                "Admin post broadcast failed for user_id=%s post_id=%s",
                user.pk,
                post_id,
            )

    return {"sent": sent, "total": total, "errors": errors, "post_id": post_id}
