"""Friend / tag / mention notifications after a feed post is created (runs after DB commit)."""
import logging
import re

from django.contrib.auth import get_user_model

from network.models import Follow, Friend, Post, PostTag
from network.notifications.service import NotificationService

User = get_user_model()
logger = logging.getLogger(__name__)


def deliver_post_created_notifications(post_id: int, author_id: int) -> None:
    """Notify tagged users, @mentions, friends, or broadcast for staff posts."""
    try:
        post = Post.objects.get(pk=post_id)
        author = User.objects.get(pk=author_id)
    except (Post.DoesNotExist, User.DoesNotExist):
        logger.warning("Post notifications skipped: post=%s author=%s", post_id, author_id)
        return

    post_content = post.postContent or ""
    tagged_user_ids_set = set(
        PostTag.objects.filter(post=post).values_list("tagged_user_id", flat=True)
    )

    for tagged_user in User.objects.filter(id__in=tagged_user_ids_set).exclude(pk=author_id):
        try:
            NotificationService.create(
                recipient=tagged_user,
                sender=author,
                notification_type="tag",
                message=f"{author.username} tagged you in a post.",
                metadata={"post_id": post.id},
            )
        except Exception:
            logger.exception("Tag notification failed post=%s user=%s", post_id, tagged_user.pk)

    mentioned_users_set = set()
    for username in re.findall(r"@(\w+)", post_content):
        try:
            mentioned_user = User.objects.get(username=username)
        except User.DoesNotExist:
            continue
        if (
            mentioned_user.id == author_id
            or mentioned_user.id in tagged_user_ids_set
            or mentioned_user.id in mentioned_users_set
        ):
            continue
        mentioned_users_set.add(mentioned_user.id)
        try:
            NotificationService.create(
                recipient=mentioned_user,
                sender=author,
                notification_type="mention",
                message=f"{author.username} mentioned you in a post.",
                metadata={"post_id": post.id},
            )
        except Exception:
            logger.exception("Mention notification failed post=%s user=%s", post_id, mentioned_user.pk)

    if author.is_staff or author.is_superuser:
        from network.notifications.tasks import broadcast_admin_post_task

        try:
            broadcast_admin_post_task.delay(post.id, author.id)
        except Exception:
            logger.exception("Admin post broadcast enqueue failed post=%s", post_id)
        return

    friend_ids_from_model = set(
        Friend.objects.filter(follower=author).values_list("following_id", flat=True)
    ) | set(Friend.objects.filter(following=author).values_list("follower_id", flat=True))
    following_ids = Follow.objects.filter(follower=author).values_list("following_id", flat=True)
    followers_ids = Follow.objects.filter(following=author).values_list("follower_id", flat=True)
    mutual_follow_ids = set(following_ids).intersection(set(followers_ids))
    friends_ids = friend_ids_from_model | mutual_follow_ids
    friends_ids -= tagged_user_ids_set | mentioned_users_set
    friends_ids.discard(author_id)

    for recipient in User.objects.filter(id__in=friends_ids):
        try:
            NotificationService.create(
                recipient=recipient,
                sender=author,
                notification_type="post",
                message=f"{author.username} shared a new post.",
                metadata={"post_id": post.id},
            )
        except Exception:
            logger.exception("Friend post notification failed post=%s user=%s", post_id, recipient.pk)
