"""
Celery tasks for community bot posting (Africa/Lagos morning & evening).
Fully automatic via Celery Beat — no manual management commands required.
"""

from __future__ import annotations

import logging

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from network.community.bootstrap import (
    bots_need_social_seed,
    ensure_community_automation,
    queue_due_posts,
    seed_bot_social_graph,
)
from network.community.services import publish_scheduled_post_full

logger = logging.getLogger(__name__)


def _community_send_push() -> bool:
    return str(getattr(settings, "COMMUNITY_POST_SEND_PUSH", "false")).lower() in ("1", "true", "yes")


@shared_task(bind=True, max_retries=2, default_retry_delay=120)
def publish_one_community_post(self, scheduled_post_id: int):
    """Publish a single queued post (notify all users + comment wave)."""
    try:
        result = publish_scheduled_post_full(
            scheduled_post_id,
            send_push=_community_send_push(),
        )
        if not result.get("ok"):
            if result.get("error") != "not_found":
                raise RuntimeError(result.get("error", "publish failed"))
        return result
    except Exception as exc:
        logger.exception("publish_one_community_post id=%s", scheduled_post_id)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=1, default_retry_delay=300)
def publish_due_community_posts_periodic(self):
    """
    Every 15 minutes: bootstrap if needed, then queue all overdue pending posts.
    Replaces manual `publish_due_community_posts` and fixed 8:00/19:00-only triggers.
    """
    try:
        ensure_community_automation()
        if bots_need_social_seed():
            seed_bot_social_graph()
        return queue_due_posts()
    except Exception as exc:
        logger.exception("publish_due_community_posts_periodic failed")
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=1, default_retry_delay=600)
def seed_community_bot_social_graph(self):
    """Background: 1k random friends + mutual followers per community bot."""
    try:
        return seed_bot_social_graph()
    except Exception as exc:
        logger.exception("seed_community_bot_social_graph failed")
        raise self.retry(exc=exc)


@shared_task
def ensure_community_automation_daily():
    """Daily safety net: bots + schedule if queue is empty on first run."""
    return ensure_community_automation()


@shared_task
def celery_community_healthcheck():
    """Lightweight beat heartbeat."""
    return {"ok": True, "ts": timezone.now().isoformat()}
