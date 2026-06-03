"""Publish community posts, notify users, comments, reactions — backend only."""

from __future__ import annotations

import logging
import random
import time
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from network.community.content import pick_comments_for_post, pick_post_engagement
from network.models import (
    Comment,
    CommunityBotAccount,
    CommunityScheduledPost,
    Like,
    Post,
    User,
)
from network.notifications.service import NotificationService

logger = logging.getLogger(__name__)

NOTIFY_BATCH_SIZE = 40
NOTIFY_BATCH_DELAY = 0.35
COMMENT_STAGGER_MIN = 75
COMMENT_STAGGER_MAX = 210
POST_STAGGER_MIN = 25
POST_STAGGER_MAX = 90


def get_active_bots():
    return list(
        CommunityBotAccount.objects.filter(is_active=True)
        .select_related("user")
        .order_by("display_order", "id")
    )


def notify_all_users_new_post(post: Post, sender: User, *, send_push: bool = False) -> int:
    """In-app notifications for every active user except the author (batched)."""
    recipients = User.objects.filter(is_active=True).exclude(id=sender.id).only("id", "username")
    total = recipients.count()
    sent = 0
    message = f"{sender.first_name or sender.username} shared a new post."
    metadata = {"post_id": post.id}
    url = f"post/{post.id}"

    for offset in range(0, total, NOTIFY_BATCH_SIZE):
        batch = list(recipients[offset : offset + NOTIFY_BATCH_SIZE])
        for user in batch:
            try:
                NotificationService.create(
                    recipient=user,
                    sender=sender,
                    notification_type="post",
                    message=message,
                    metadata=metadata,
                    url=url,
                    send_push=send_push,
                )
                sent += 1
            except Exception:
                logger.exception("Community notify failed for user_id=%s post_id=%s", user.id, post.id)
        if offset + NOTIFY_BATCH_SIZE < total:
            time.sleep(NOTIFY_BATCH_DELAY)
    return sent


def apply_reaction_boost(
    post: Post,
    other_bot_users: list[User],
    *,
    boost: int,
    bot_like_count: int,
) -> None:
    """Displayed reactions = bot Like rows + reaction_display_boost (varies per post)."""
    post.reaction_display_boost = boost
    post.save(update_fields=["reaction_display_boost"])
    random.shuffle(other_bot_users)
    for bot_user in other_bot_users[: min(bot_like_count, len(other_bot_users))]:
        if not Like.objects.filter(user=bot_user, post=post).exists():
            Like.objects.create(user=bot_user, post=post)


@transaction.atomic
def publish_scheduled_post(scheduled: CommunityScheduledPost) -> tuple[Post, int]:
    """Create live Post from queue row; idempotent if already published."""
    scheduled = (
        CommunityScheduledPost.objects.select_for_update()
        .select_related("author__user")
        .get(pk=scheduled.pk)
    )
    if scheduled.status == CommunityScheduledPost.Status.PUBLISHED and scheduled.published_post_id:
        post = scheduled.published_post
        return post, post.postComment.count()

    author_user = scheduled.author.user
    boost, bot_likes, _comment_target = pick_post_engagement(
        f"scheduled:{scheduled.pk}:{scheduled.author_id}:{scheduled.content[:80]}"
    )
    now = timezone.now()
    post = Post.objects.create(
        user=author_user,
        postContent=scheduled.content,
        timestamp=now,
        reaction_display_boost=boost,
    )
    scheduled.status = CommunityScheduledPost.Status.PUBLISHED
    scheduled.published_post = post
    scheduled.error_message = ""
    scheduled.save(update_fields=["status", "published_post", "error_message"])

    bots = get_active_bots()
    other_users = [b.user for b in bots if b.user_id != author_user.id]
    apply_reaction_boost(post, other_users, boost=boost, bot_like_count=bot_likes)

    return post, _comment_target


def create_community_comment(post: Post, commenter: User, message: str) -> Comment:
    return Comment.objects.create(
        author=commenter,
        post=post,
        message=message[:10000],
        timestamp=timezone.now(),
    )


def schedule_comment_wave(
    post: Post,
    author_user: User,
    comment_count: int | None = None,
    *,
    base_time=None,
) -> int:
    """Create comments from other bots with staggered timestamps (spread over ~30–60 min)."""
    bots = get_active_bots()
    other_usernames = [b.user.username for b in bots if b.user_id != author_user.id]
    if comment_count is None:
        _, _, comment_count = pick_post_engagement(f"comments:{post.id}:{post.postContent[:80]}")
    comment_count = max(0, min(comment_count, len(other_usernames)))
    pairs = pick_comments_for_post(
        post.postContent or "", other_usernames, count=comment_count
    )
    users_by_name = {b.user.username: b.user for b in bots}
    base = base_time or timezone.now()
    created = 0
    for i, (uname, msg) in enumerate(pairs):
        commenter = users_by_name.get(uname)
        if not commenter:
            continue
        offset_minutes = (i + 1) * random.randint(2, 4)
        ts = base + timedelta(minutes=offset_minutes, seconds=random.randint(5, 55))
        Comment.objects.create(
            author=commenter,
            post=post,
            message=msg,
            timestamp=ts,
        )
        created += 1
    return created


def publish_scheduled_post_full(scheduled_id: int, *, send_push: bool = False) -> dict:
    """Publish post, notify all users, add comments — single scheduled row."""
    try:
        scheduled = CommunityScheduledPost.objects.select_related("author__user").get(pk=scheduled_id)
    except CommunityScheduledPost.DoesNotExist:
        return {"ok": False, "error": "not_found"}

    if scheduled.status == CommunityScheduledPost.Status.PUBLISHED:
        post = scheduled.published_post
        return {"ok": True, "post_id": post.id if post else None, "skipped": True}

    if scheduled.status != CommunityScheduledPost.Status.PUBLISHING:
        scheduled.status = CommunityScheduledPost.Status.PUBLISHING
        scheduled.save(update_fields=["status"])

    try:
        post, comment_target = publish_scheduled_post(scheduled)
        author = scheduled.author.user
        notified = notify_all_users_new_post(post, author, send_push=send_push)
        comments = schedule_comment_wave(post, author, comment_count=comment_target)
        return {"ok": True, "post_id": post.id, "notified": notified, "comments": comments}
    except Exception as exc:
        logger.exception("publish_scheduled_post_full failed id=%s", scheduled_id)
        scheduled.status = CommunityScheduledPost.Status.FAILED
        scheduled.error_message = str(exc)[:500]
        scheduled.save(update_fields=["status", "error_message"])
        return {"ok": False, "error": str(exc)}
