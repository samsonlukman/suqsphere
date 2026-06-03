"""Idempotent community bot + schedule setup (used by Celery and management commands)."""

from __future__ import annotations

import logging
import os
import random
from datetime import date, datetime, time, timedelta, timezone as dt_timezone

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from network.community.content import (
    COMMUNITY_BOT_PROFILES,
    generate_post_contents,
    generate_post_text,
)
from network.models import (
    Comment,
    CommunityBotAccount,
    CommunityScheduledPost,
    Follow,
    Friend,
    Like,
    Post,
    User,
)

try:
    from zoneinfo import ZoneInfo
except ImportError:
    from backports.zoneinfo import ZoneInfo  # type: ignore

logger = logging.getLogger(__name__)

LAGOS = ZoneInfo("Africa/Lagos")
MORNING_TIME = time(8, 0)
EVENING_TIME = time(19, 0)
TOTAL_POSTS = 400
DAYS_OF_CONTENT = 10
STALE_PUBLISHING_MINUTES = 90
SOCIAL_BATCH_SIZE = 500


def _social_rng(username: str, display_order: int) -> random.Random:
    return random.Random(f"community-social:{username}:{display_order}")


def _bot_social_plan(username: str, display_order: int) -> tuple[int, int, int]:
    """
    Per-bot uneven targets: (mutual friends, following-only, followers-only).
    Final counts: friends, following = friends + following-only, followers = friends + followers-only.
    All three totals are guaranteed to differ.
    """
    r = _social_rng(username, display_order)
    friends = r.randint(
        int(getattr(settings, "COMMUNITY_BOT_FRIENDS_MIN", 380)),
        int(getattr(settings, "COMMUNITY_BOT_FRIENDS_MAX", 890)),
    )
    extra_following = r.randint(
        int(getattr(settings, "COMMUNITY_BOT_EXTRA_FOLLOWING_MIN", 22)),
        int(getattr(settings, "COMMUNITY_BOT_EXTRA_FOLLOWING_MAX", 248)),
    )
    extra_followers = r.randint(
        int(getattr(settings, "COMMUNITY_BOT_EXTRA_FOLLOWERS_MIN", 17)),
        int(getattr(settings, "COMMUNITY_BOT_EXTRA_FOLLOWERS_MAX", 262)),
    )
    min_gap = int(getattr(settings, "COMMUNITY_BOT_SOCIAL_MIN_GAP", 18))
    for _ in range(48):
        following_total = friends + extra_following
        followers_total = friends + extra_followers
        if (
            len({friends, following_total, followers_total}) == 3
            and abs(following_total - followers_total) >= min_gap
        ):
            return friends, extra_following, extra_followers
        extra_following = r.randint(22, 248)
        extra_followers = r.randint(17, 262)
    extra_following += min_gap + r.randint(1, 40)
    return friends, extra_following, extra_followers


def _bot_social_counts(bot_user: User) -> dict[str, int]:
    following_ids = set(
        Follow.objects.filter(follower=bot_user).values_list("following_id", flat=True)
    )
    follower_ids = set(
        Follow.objects.filter(following=bot_user).values_list("follower_id", flat=True)
    )
    mutual = following_ids & follower_ids
    return {
        "friends": len(mutual),
        "following": len(following_ids),
        "followers": len(follower_ids),
    }


def clear_bot_social_edges(bot_user: User) -> None:
    Friend.objects.filter(follower=bot_user).delete()
    Friend.objects.filter(following=bot_user).delete()
    Follow.objects.filter(follower=bot_user).delete()
    Follow.objects.filter(following=bot_user).delete()


def _bot_has_planned_social(bot_user: User, display_order: int) -> bool:
    friends_t, extra_f, extra_fl = _bot_social_plan(bot_user.username, display_order)
    counts = _bot_social_counts(bot_user)
    if counts["friends"] != friends_t:
        return False
    if counts["following"] != friends_t + extra_f:
        return False
    if counts["followers"] != friends_t + extra_fl:
        return False
    return len({counts["friends"], counts["following"], counts["followers"]}) == 3


def _legacy_bot_username(username: str) -> str:
    return f"{username}_sq" if not username.endswith("_sq") else username


def _resolve_or_create_bot_user(profile: dict, password: str) -> tuple[User, bool]:
    """Find by new username, migrate from legacy *_sq, or create."""
    username = profile["username"]
    legacy = _legacy_bot_username(username)
    created = False

    user = User.objects.filter(username=username).first()
    if user is None and legacy != username:
        user = User.objects.filter(username=legacy).first()
        if user is not None:
            if User.objects.filter(username=username).exclude(pk=user.pk).exists():
                alt = f"{profile['first_name'].lower()}_{profile['last_name'].lower()}_{profile.get('state', 'ng').lower()}"
                if not User.objects.filter(username=alt).exclude(pk=user.pk).exists():
                    logger.info("Username %s taken; renaming bot %s → %s", username, legacy, alt)
                    username = alt
                    user.username = username
                    user.email = f"{username}@community.suqsphere.internal"
                    user.save(update_fields=["username", "email"])
                else:
                    logger.error("Cannot rename bot %s → %s: username taken", legacy, username)
                    user = User.objects.filter(username=username).first()
            else:
                user.username = username
                user.email = f"{username}@community.suqsphere.internal"
                user.save(update_fields=["username", "email"])
                logger.info("Renamed community bot %s → %s", legacy, username)

    if user is None:
        user = User.objects.create(
            username=username,
            first_name=profile["first_name"],
            last_name=profile["last_name"],
            email=f"{username}@community.suqsphere.internal",
            is_active=True,
            is_staff=False,
            is_superuser=False,
            country="Nigeria",
            state=profile.get("state", ""),
            about=profile.get("about", ""),
        )
        created = True

    user.first_name = profile["first_name"]
    user.last_name = profile["last_name"]
    user.about = profile.get("about", "")
    user.state = profile.get("state", "")
    user.country = "Nigeria"
    user.is_staff = False
    user.is_superuser = False
    user.is_active = True
    user.set_password(password)
    user.save()
    return user, created


def _bulk_social_edges(
    bot_user: User,
    mutual_ids: list[int],
    following_only_ids: list[int],
    followers_only_ids: list[int],
) -> tuple[int, int]:
    follows: list[Follow] = []
    friends: list[Friend] = []
    for other_id in mutual_ids:
        follows.append(Follow(follower=bot_user, following_id=other_id))
        follows.append(Follow(follower_id=other_id, following=bot_user))
        friends.append(Friend(follower=bot_user, following_id=other_id))
        friends.append(Friend(follower_id=other_id, following=bot_user))
    for other_id in following_only_ids:
        follows.append(Follow(follower=bot_user, following_id=other_id))
    for other_id in followers_only_ids:
        follows.append(Follow(follower_id=other_id, following=bot_user))
    follow_n = len(Follow.objects.bulk_create(follows, ignore_conflicts=True))
    friend_n = len(Friend.objects.bulk_create(friends, ignore_conflicts=True))
    return follow_n, friend_n


def _seed_one_bot_social(
    bot_user: User,
    display_order: int,
    pool: list[int],
    rng: random.Random,
) -> dict:
    friends_n, extra_following_n, extra_followers_n = _bot_social_plan(
        bot_user.username, display_order
    )
    need_total = friends_n + extra_following_n + extra_followers_n
    used: set[int] = set()
    candidates = [uid for uid in pool if uid not in used]

    def take(n: int) -> list[int]:
        nonlocal candidates
        rng.shuffle(candidates)
        picked = candidates[:n]
        candidates = candidates[n:]
        used.update(picked)
        return picked

    if len(pool) < need_total:
        logger.warning(
            "Bot %s: pool too small (%s < %s)",
            bot_user.username,
            len(pool),
            need_total,
        )

    mutual_ids = take(min(friends_n, len(candidates)))
    following_only_ids = take(min(extra_following_n, len(candidates)))
    followers_only_ids = take(min(extra_followers_n, len(candidates)))

    with transaction.atomic():
        clear_bot_social_edges(bot_user)
        follow_n, friend_n = _bulk_social_edges(
            bot_user, mutual_ids, following_only_ids, followers_only_ids
        )
    counts = _bot_social_counts(bot_user)
    return {
        "username": bot_user.username,
        "planned": {
            "friends": friends_n,
            "following": friends_n + extra_following_n,
            "followers": friends_n + extra_followers_n,
        },
        "actual": counts,
        "follow_rows": follow_n,
        "friend_rows": friend_n,
    }


def seed_bot_social_graph() -> dict:
    """
    Each bot gets unique, uneven friends / following / follower counts
    (mutual friends + one-way follows in each direction).
    """
    bots = list(
        CommunityBotAccount.objects.filter(is_active=True)
        .select_related("user")
        .order_by("display_order", "id")
    )
    if not bots:
        return {"ok": False, "error": "no_bots"}

    bot_user_ids = {b.user_id for b in bots}
    pool = list(
        User.objects.filter(is_active=True)
        .exclude(id__in=bot_user_ids)
        .values_list("id", flat=True)
    )
    if not pool:
        logger.warning("No users available to friend community bots")
        return {"ok": True, "bots": 0, "pool_size": 0}

    rng = random.Random()
    per_bot = []
    total_follows = 0
    total_friends = 0

    for bot in bots:
        if _bot_has_planned_social(bot.user, bot.display_order):
            per_bot.append({"username": bot.user.username, "skipped": True})
            continue
        result = _seed_one_bot_social(bot.user, bot.display_order, pool[:], rng)
        per_bot.append(result)
        total_follows += result.get("follow_rows", 0)
        total_friends += result.get("friend_rows", 0)

    return {
        "ok": True,
        "bots": len(bots),
        "pool_size": len(pool),
        "follow_rows_created": total_follows,
        "friend_rows_created": total_friends,
        "per_bot": per_bot,
    }


def bots_need_social_seed() -> bool:
    for bot in CommunityBotAccount.objects.filter(is_active=True).select_related("user"):
        if not _bot_has_planned_social(bot.user, bot.display_order):
            return True
    return False


def _bot_password() -> str:
    return os.environ.get("COMMUNITY_BOT_PASSWORD", "SuqCommunity2026!")


def _lagos_today() -> date:
    return timezone.now().astimezone(LAGOS).date()


def ensure_bots() -> int:
    """Create or update 20 bot accounts. Returns number of bots active."""
    password = _bot_password()
    with transaction.atomic():
        for order, profile in enumerate(COMMUNITY_BOT_PROFILES):
            user, _ = _resolve_or_create_bot_user(profile, password)

            bot, _ = CommunityBotAccount.objects.get_or_create(
                user=user,
                defaults={"display_order": order, "is_active": True},
            )
            bot.display_order = order
            bot.is_active = True
            bot.save()

        valid_usernames = {p["username"] for p in COMMUNITY_BOT_PROFILES}
        CommunityBotAccount.objects.filter(user__username__endswith="_sq").update(is_active=False)
        CommunityBotAccount.objects.exclude(user__username__in=valid_usernames).update(
            is_active=False
        )

    return CommunityBotAccount.objects.filter(is_active=True).count()


def schedule_posts(start: date | None = None) -> int:
    """Bulk-create 400 pending scheduled posts. Returns rows created."""
    start = start or _lagos_today()
    bots = list(
        CommunityBotAccount.objects.filter(is_active=True).order_by("display_order", "id")
    )
    if len(bots) < len(COMMUNITY_BOT_PROFILES):
        ensure_bots()
        bots = list(
            CommunityBotAccount.objects.filter(is_active=True).order_by("display_order", "id")
        )

    contents = generate_post_contents(TOTAL_POSTS)
    idx = 0
    batch: list[CommunityScheduledPost] = []

    for day_offset in range(DAYS_OF_CONTENT):
        day = start + timedelta(days=day_offset)
        for bot in bots:
            for slot, slot_time in (
                (CommunityScheduledPost.Slot.MORNING, MORNING_TIME),
                (CommunityScheduledPost.Slot.EVENING, EVENING_TIME),
            ):
                if idx >= TOTAL_POSTS:
                    break
                jitter_min = random.randint(0, 45)
                scheduled_local = datetime.combine(day, slot_time, tzinfo=LAGOS) + timedelta(
                    minutes=jitter_min
                )
                scheduled_utc = scheduled_local.astimezone(dt_timezone.utc)
                batch.append(
                    CommunityScheduledPost(
                        author=bot,
                        content=contents[idx],
                        slot=slot,
                        scheduled_at=scheduled_utc,
                        status=CommunityScheduledPost.Status.PENDING,
                    )
                )
                idx += 1
            if idx >= TOTAL_POSTS:
                break
        if idx >= TOTAL_POSTS:
            break

    CommunityScheduledPost.objects.bulk_create(batch, batch_size=100)
    return len(batch)


def reset_stale_publishing() -> int:
    """Return stuck PUBLISHING rows to PENDING so Beat can retry."""
    cutoff = timezone.now() - timedelta(minutes=STALE_PUBLISHING_MINUTES)
    updated = CommunityScheduledPost.objects.filter(
        status=CommunityScheduledPost.Status.PUBLISHING,
        scheduled_at__lt=cutoff,
    ).update(status=CommunityScheduledPost.Status.PENDING, error_message="")
    if updated:
        logger.warning("Reset %s stale community posts from PUBLISHING to PENDING", updated)
    return updated


def refresh_pending_scheduled_contents() -> int:
    """Regenerate queued post text (drops outdated Ramadan lines, fresh topic pool)."""
    updated = 0
    qs = CommunityScheduledPost.objects.filter(
        status=CommunityScheduledPost.Status.PENDING
    ).select_related("author__user")
    for sp in qs:
        needs = "ramadan" in (sp.content or "").lower()
        if not needs:
            continue
        sp.content = generate_post_text(sp.author.user.username, sp.pk, sp.slot)
        sp.save(update_fields=["content"])
        updated += 1
    if updated:
        logger.info("Refreshed %s pending scheduled posts (removed Ramadan / stale copy)", updated)
    return updated


def needs_engagement_rebalance() -> bool:
    """True if published bot posts still use the old uniform 20 boost + 19 comments pattern."""
    from django.db.models import Count

    bot_ids = list(
        CommunityBotAccount.objects.filter(is_active=True).values_list("user_id", flat=True)
    )
    if not bot_ids:
        return False
    return (
        Post.objects.filter(user_id__in=bot_ids, reaction_display_boost=20)
        .annotate(comment_n=Count("postComment"))
        .filter(comment_n=19)
        .exists()
    )


def rebalance_published_community_engagement() -> dict:
    """Randomize likes + comments on live community bot posts (one-time cleanup)."""
    from network.community.content import pick_post_engagement
    from network.community.services import apply_reaction_boost, schedule_comment_wave

    bot_accounts = list(
        CommunityBotAccount.objects.filter(is_active=True).select_related("user")
    )
    bot_user_ids = {b.user_id for b in bot_accounts}
    if not bot_user_ids:
        return {"ok": True, "posts": 0}

    posts = Post.objects.filter(user_id__in=bot_user_ids)
    fixed = 0
    for post in posts:
        boost, bot_likes, comment_count = pick_post_engagement(
            f"rebalance:{post.id}:{post.user_id}"
        )
        Like.objects.filter(post=post, user_id__in=bot_user_ids).delete()
        Comment.objects.filter(post=post, author_id__in=bot_user_ids).exclude(
            author_id=post.user_id
        ).delete()
        post.reaction_display_boost = boost
        post.save(update_fields=["reaction_display_boost"])
        other_users = [b.user for b in bot_accounts if b.user_id != post.user_id]
        apply_reaction_boost(post, other_users, boost=boost, bot_like_count=bot_likes)
        schedule_comment_wave(
            post,
            post.user,
            comment_count=comment_count,
            base_time=post.timestamp,
        )
        fixed += 1
    return {"ok": True, "posts_rebalanced": fixed}


def ensure_community_automation() -> dict:
    """
    Idempotent: ensure bots exist; schedule 400 posts only when nothing is queued yet
  and fewer than 400 have ever been scheduled (first deploy).
    """
    bots = ensure_bots()
    pending_refreshed = refresh_pending_scheduled_contents()
    engagement_rebalanced = 0
    if needs_engagement_rebalance():
        result = rebalance_published_community_engagement()
        engagement_rebalanced = result.get("posts_rebalanced", 0)

    pending = CommunityScheduledPost.objects.filter(
        status=CommunityScheduledPost.Status.PENDING
    ).count()
    total = CommunityScheduledPost.objects.count()
    scheduled_new = 0

    auto_reschedule = getattr(settings, "COMMUNITY_AUTO_RESCHEDULE", False)
    if pending == 0 and (total == 0 or (auto_reschedule and total >= TOTAL_POSTS)):
        scheduled_new = schedule_posts(_lagos_today())
        logger.info("Scheduled %s new community posts (start=%s)", scheduled_new, _lagos_today())

    return {
        "bots": bots,
        "pending": pending,
        "scheduled_new": scheduled_new,
        "total_scheduled": CommunityScheduledPost.objects.count(),
        "social_needs_seed": bots_need_social_seed(),
        "pending_content_refreshed": pending_refreshed,
        "posts_engagement_rebalanced": engagement_rebalanced,
    }


def queue_due_posts(*, max_per_run: int | None = None) -> dict:
    """
    Claim due PENDING posts and enqueue staggered publish tasks.
    Safe to run every 15 minutes (idempotent claims).
    """
    from network.community.tasks import publish_one_community_post
    from network.community.services import POST_STAGGER_MAX, POST_STAGGER_MIN

    reset_stale_publishing()
    limit = max_per_run or int(getattr(settings, "COMMUNITY_MAX_QUEUE_PER_RUN", 25))
    now = timezone.now()

    due_ids = list(
        CommunityScheduledPost.objects.filter(
            status=CommunityScheduledPost.Status.PENDING,
            scheduled_at__lte=now,
        )
        .order_by("scheduled_at")
        .values_list("id", flat=True)[:limit]
    )

    queued = 0
    countdown = 0
    for sp_id in due_ids:
        claimed = CommunityScheduledPost.objects.filter(
            pk=sp_id,
            status=CommunityScheduledPost.Status.PENDING,
        ).update(status=CommunityScheduledPost.Status.PUBLISHING)
        if not claimed:
            continue
        publish_one_community_post.apply_async(args=[sp_id], countdown=countdown)
        countdown += random.randint(POST_STAGGER_MIN, POST_STAGGER_MAX)
        queued += 1

    if queued:
        logger.info("Queued %s community publish task(s), span ~%ss", queued, countdown)
    return {"ok": True, "queued": queued, "checked": len(due_ids)}
