"""
Batch broadcast of one Islamic quote push per scheduled slot.
Designed for low memory use on EC2: chunked user IDs, batched delays, one quote consumed per run.
"""
import logging
import time

from django.core.cache import cache
from django.db import transaction
from django.db.models import Prefetch

from network.models import DeviceToken, IslamicQuote, Notification, User
from network.notifications.utils import send_push

logger = logging.getLogger(__name__)

BATCH_SIZE = 50
BATCH_DELAY_SECONDS = 0.4
LOCK_TTL_SECONDS = 60 * 55  # slightly under 1 hour — prevents double-fire if beat overlaps

SLOT_TITLES = {
    "morning": "🌅 Daily Wisdom",
    "evening": "🌙 Evening Reflection",
}


def _lock_key(run_slot: str) -> str:
    from django.utils import timezone

    local_date = timezone.localdate()
    return f"islamic_quote_sent:{run_slot}:{local_date.isoformat()}"


def reserve_next_quote():
    """
    Lock the oldest unused quote (not deleted yet).
    Caller must delete after a successful broadcast.
    """
    with transaction.atomic():
        return (
            IslamicQuote.objects.select_for_update(skip_locked=True)
            .order_by("id")
            .first()
        )


def pop_next_quote():
    """Atomically take and delete the oldest quote (for tests / manual use)."""
    with transaction.atomic():
        quote = reserve_next_quote()
        if not quote:
            return None
        payload = (quote.text, quote.source or "", quote.category)
        quote.delete()
        return payload


def broadcast_islamic_quote(run_slot: str = "morning") -> dict:
    """
    Send one quote to every user with a registered push token.
    run_slot: 'morning' (9:00 WAT) or 'evening' (20:30 WAT).
    """
    run_slot = (run_slot or "morning").lower()
    if run_slot not in SLOT_TITLES:
        run_slot = "morning"

    lock_key = _lock_key(run_slot)
    if cache.get(lock_key):
        logger.info("Islamic quote (%s) already sent today; skipping.", run_slot)
        return {"status": "skipped", "reason": "already_sent_today", "run_slot": run_slot}

    popped = pop_next_quote()
    if not popped:
        logger.warning("Islamic quote pool empty; no push sent (%s).", run_slot)
        return {"status": "skipped", "reason": "pool_empty", "run_slot": run_slot}

    text, source, category = popped
    if source:
        message = f"{text}\n— {source}"
    else:
        message = text

    title = SLOT_TITLES[run_slot]
    push_data = {
        "type": "islamic_quote",
        "notification_type": "system",
        "run_slot": run_slot,
        "category": category,
    }
    metadata = {
        "islamic_quote": True,
        "run_slot": run_slot,
        "quote_category": category,
        "quote_source": source,
    }

    user_ids = list(
        DeviceToken.objects.values_list("user_id", flat=True).distinct()
    )
    total_users = len(user_ids)
    pushes_sent = 0
    notifications_created = 0

    logger.info(
        "Islamic quote (%s): sending to %s users in batches of %s",
        run_slot,
        total_users,
        BATCH_SIZE,
    )

    for offset in range(0, total_users, BATCH_SIZE):
        chunk_ids = user_ids[offset : offset + BATCH_SIZE]
        users = (
            User.objects.filter(id__in=chunk_ids, is_active=True)
            .prefetch_related(
                Prefetch("device_tokens", queryset=DeviceToken.objects.only("id", "user_id", "token"))
            )
            .only("id", "username")
        )

        to_create = []
        for user in users:
            to_create.append(
                Notification(
                    recipient_id=user.id,
                    sender=None,
                    notification_type="system",
                    message=message,
                    metadata=metadata,
                )
            )

        if to_create:
            Notification.objects.bulk_create(to_create, batch_size=BATCH_SIZE)
            notifications_created += len(to_create)

        for user in users:
            for dt in user.device_tokens.all():
                token = (dt.token or "").strip()
                if not token:
                    continue
                try:
                    send_push(
                        token,
                        title,
                        message,
                        data=push_data,
                        category_id="islamic_quote",
                    )
                    pushes_sent += 1
                except Exception:
                    logger.exception("Islamic quote push failed for user_id=%s", user.id)

        if offset + BATCH_SIZE < total_users:
            time.sleep(BATCH_DELAY_SECONDS)

    cache.set(lock_key, 1, timeout=LOCK_TTL_SECONDS)

    result = {
        "status": "ok",
        "run_slot": run_slot,
        "users": total_users,
        "notifications": notifications_created,
        "pushes": pushes_sent,
        "remaining_quotes": IslamicQuote.objects.count(),
    }
    logger.info("Islamic quote broadcast complete: %s", result)
    return result
