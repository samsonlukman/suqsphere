"""Notifications after a feed post is saved (must not block or roll back post creation)."""
import logging
import re

from django.contrib.auth import get_user_model

from network.models import Follow, Friend, Post, PostTag
from network.notifications.service import NotificationService

User = get_user_model()
logger = logging.getLogger(__name__)


def notify_after_post_created(
    post_id: int,
    sender_id: int,
    post_content: str,
    tagged_user_ids: list,
) -> None:
    try:
        sender = User.objects.get(pk=sender_id)
        post = Post.objects.get(pk=post_id)
    except (User.DoesNotExist, Post.DoesNotExist):
        logger.warning("Post notifications skipped: post=%s sender=%s", post_id, sender_id)
        return

    tagged_user_ids_set = set()
    for user_id in tagged_user_ids or []:
        try:
            tagged_user = User.objects.get(id=int(user_id))
            PostTag.objects.get_or_create(post=post, tagged_user=tagged_user)
            tagged_user_ids_set.add(tagged_user.id)
            if tagged_user != sender:
                NotificationService.create(
                    recipient=tagged_user,
                    sender=sender,
                    notification_type="tag",
                    message=f"{sender.username} tagged you in a post.",
                    metadata={"post_id": post.id},
                )
        except (User.DoesNotExist, ValueError, TypeError):
            continue

    mentioned_users_set = set()
    for username in re.findall(r"@(\w+)", post_content or ""):
        try:
            mentioned_user = User.objects.get(username=username)
            if (
                mentioned_user.id != sender.id
                and mentioned_user.id not in tagged_user_ids_set
            ):
                NotificationService.create(
                    recipient=mentioned_user,
                    sender=sender,
                    notification_type="mention",
                    message=f"{sender.username} mentioned you in a post.",
                    metadata={"post_id": post.id},
                )
                mentioned_users_set.add(mentioned_user.id)
        except User.DoesNotExist:
            continue

    if sender.is_staff or sender.is_superuser:
        from network.notifications.tasks import broadcast_admin_post_task

        broadcast_admin_post_task.delay(post.id, sender.id)
        return

    friend_ids_from_model = set(
        Friend.objects.filter(follower=sender).values_list("following_id", flat=True)
    ) | set(Friend.objects.filter(following=sender).values_list("follower_id", flat=True))
    following_ids = Follow.objects.filter(follower=sender).values_list(
        "following_id", flat=True
    )
    followers_ids = Follow.objects.filter(following=sender).values_list(
        "follower_id", flat=True
    )
    mutual_follow_ids = set(following_ids).intersection(set(followers_ids))
    friends_ids = friend_ids_from_model | mutual_follow_ids
    friends_ids -= tagged_user_ids_set | mentioned_users_set
    friends_ids.discard(sender.id)

    for recipient in User.objects.filter(id__in=friends_ids):
        try:
            NotificationService.create(
                recipient=recipient,
                sender=sender,
                notification_type="post",
                message=f"{sender.username} shared a new post.",
                metadata={"post_id": post.id},
            )
        except Exception:
            logger.exception(
                "Friend post notification failed recipient=%s post=%s",
                recipient.pk,
                post_id,
            )
