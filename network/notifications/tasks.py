# ============================================================
# Imports
# ============================================================
from celery import shared_task
import os
import time
from dotenv import load_dotenv
from datetime import timedelta
from django.utils import timezone
from django.core.cache import cache

from openai import OpenAI, APIError

from network.models import User, Notification, Product, DeviceToken
from .service import NotificationService
from .ramadan_reminders import get_reminder_for_day
from .islamic_quote_broadcast import broadcast_islamic_quote
from network.notifications.utils import send_push


# ============================================================
# Environment & OpenAI Client (lazy – only when AI task runs)
# ============================================================
load_dotenv()


def _get_openai_client():
    """Return OpenAI client only if API key is set; else None. Avoids import-time error."""
    key = os.getenv("OPENAI_API_KEY")
    if not key or not key.strip():
        return None
    return OpenAI(api_key=key)

# ============================================================
# 🧪 Test task (no side effects – use to verify Celery is working)
# ============================================================
@shared_task
def celery_test_task(message="Celery is working!"):
    """Call this from Django shell to verify the worker runs tasks. No DB or push."""
    print(f"✅ [CELERY TEST] {message}")
    return {"status": "ok", "message": message}


# ============================================================
# 🌅 Daily AI Motivation Task
# ============================================================
@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 15})
def send_ai_motivation_notifications(self):
    """Send motivational AI messages to all users at 9 AM daily."""

    print("=" * 80)
    print("🌅 DAILY AI TASK: Starting AI motivation notifications")
    print("=" * 80)

    users = User.objects.all()
    user_count = users.count()
    print(f"📊 Total users to process: {user_count}")

    client = _get_openai_client()
    if not client:
        print("⚠️ OPENAI_API_KEY not set; skipping AI motivation task.")
        return

    for index, user in enumerate(users, 1):
        try:
            print(f"\n[{index}/{user_count}] Processing user: {user.username} (ID: {user.id})")

            prompt = (
                f"Write a short, gentle motivational or reflective message for {user.username} "
                f"about productivity, peace, or balance in life from the Qur'an and Sunnah."
            )

            print("🤖 Generating AI message...")

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a gentle Islamic motivational writer. Keep messages short and uplifting."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    },
                ],
                max_tokens=120,
            )

            ai_message = response.choices[0].message.content.strip()

            print(f"✅ AI message generated: {ai_message[:60]}...")

            # ------------------------------------------------
            # Save notification to DB
            # ------------------------------------------------
            NotificationService.create(
                recipient=user,
                notification_type="ai_daily",
                message=ai_message,
            )
            print("✅ Notification saved to database")

            # ------------------------------------------------
            # Send push notifications
            # ------------------------------------------------
            device_tokens = user.device_tokens.all()
            token_count = device_tokens.count()
            print(f"📱 Found {token_count} device token(s)")

            for token_obj in device_tokens:
                if token_obj.token:
                    send_push(
                        token_obj.token,
                        "🌅 Morning Motivation",
                        ai_message
                    )
                    print(f"✅ Push sent to device: {token_obj.token[:20]}...")

            print(f"✅ Completed processing user: {user.username}")

        except APIError as e:
            print(f"⚠️ OpenAI API error for {user.username}: {str(e)}")
            import traceback
            print(f"📋 Traceback:\n{traceback.format_exc()}")
            # Re-raise to allow Celery retry
            raise
        except Exception as e:
            print(f"⚠️ ERROR sending AI message to {user.username}: {str(e)}")
            import traceback
            print(f"📋 Traceback:\n{traceback.format_exc()}")
            # Re-raise to allow Celery retry
            raise

    print("\n" + "=" * 80)
    print(f"✅ DAILY AI TASK COMPLETED: Processed {user_count} users")
    print("=" * 80 + "\n")


# ============================================================
# 🛍️ Daily Market Update Task
# ============================================================
@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 10})
def send_market_update_notifications(self):
    """Send marketplace updates to all users at 12 PM daily."""

    users = User.objects.all()
    since = timezone.now() - timedelta(hours=24)

    recent_products = (
        Product.objects
        .filter(created_at__gte=since)
        .order_by("-created_at")[:5]
    )

    print(f"🛍️ Starting market update notifications for {users.count()} users...")
    print(f"📦 Found {recent_products.count()} recent products")

    for user in users:
        try:
            if recent_products.exists():
                product_titles = ", ".join(p.title for p in recent_products)
                market_msg = f"🛍️ See what other Muslims are selling today: {product_titles}."
            else:
                market_msg = "🛍️ Discover what Muslims are buying and selling around you today!"

            # Save notification
            NotificationService.create(
                recipient=user,
                notification_type="daily_market_update",
                message=market_msg,
            )

            # Send push notifications
            device_tokens = user.device_tokens.all()
            for token_obj in device_tokens:
                if token_obj.token:
                    send_push(
                        token_obj.token,
                        "🛍️ SuqSphere Market",
                        market_msg
                    )

        except Exception as e:
            print(f"⚠️ Error sending market update to {user.username}: {e}")
            raise e

    print(f"✅ Completed market update notifications for {users.count()} users")


# ============================================================
# 🌙 Ramadan reminder task (10am and 9pm daily)
# ============================================================
RAMADAN_CACHE_KEY = "ramadan_reminder_day"
BATCH_SIZE = 50
BATCH_DELAY_SECONDS = 0.4


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 60})
def send_ramadan_reminder(self, run_slot="10am"):
    """
    Send one Ramadan reminder to all users as a top popup (push).
    run_slot: '10am' or '9pm'. Only at 10am do we advance the day (1–20) for the next run.
    Lightweight: batches of BATCH_SIZE users with a short delay to avoid overloading the server.
    """
    print("=" * 60)
    print(f"🌙 RAMADAN REMINDER ({run_slot}) starting")
    print("=" * 60)

    # Current day (1–20): 10am advances it, 9pm reuses same day
    day = cache.get(RAMADAN_CACHE_KEY, 1)
    message = get_reminder_for_day(day)

    if not message or not message.strip():
        print("⚠️ No reminder text for this day; skipping.")
        return

    title = "🌙 Ramadan Reminder"
    push_data = {"type": "ramadan_reminder", "notification_type": "ramadan_reminder"}

    user_ids = DeviceToken.objects.values_list("user_id", flat=True).distinct()
    users = list(User.objects.filter(id__in=user_ids))
    total = len(users)
    print(f"📱 Sending to {total} users (batches of {BATCH_SIZE})")

    for i in range(0, total, BATCH_SIZE):
        batch = users[i : i + BATCH_SIZE]
        for user in batch:
            try:
                Notification.objects.create(
                    recipient=user,
                    sender=None,
                    notification_type="system",
                    message=message,
                    metadata={"ramadan_reminder": True},
                )
                for dt in user.device_tokens.all():
                    if dt.token:
                        send_push(dt.token, title, message, data=push_data, category_id="ramadan_reminder")
            except Exception as e:
                print(f"⚠️ Ramadan push failed for {user.username}: {e}")
        if i + BATCH_SIZE < total:
            time.sleep(BATCH_DELAY_SECONDS)

    # Only at 10am: advance day for tomorrow (1–20, then wrap to 1)
    if run_slot == "10am":
        next_day = (day % 20) + 1
        cache.set(RAMADAN_CACHE_KEY, next_day, timeout=60 * 60 * 24 * 2)  # 2 days TTL
        print(f"📅 Next reminder day set to {next_day}")

    print(f"✅ Ramadan reminder ({run_slot}) completed for day {day}")


# ============================================================
# 🧪 Test: send one Ramadan reminder to a single user (for top-popup testing)
# ============================================================
@shared_task
def send_ramadan_reminder_test(username=None, user_id=None):
    """
    Send one Ramadan reminder push to a single user. Use for testing the in-app top popup.
    Have the app in FOREGROUND when you trigger this so the banner appears.
    Example: send_ramadan_reminder_test.delay(username='your_username')
    """
    user = None
    if user_id:
        user = User.objects.filter(id=user_id).first()
    if not user and username:
        user = User.objects.filter(username=username).first()
    if not user:
        print("❌ No user found for username=%s user_id=%s" % (username, user_id))
        return
    day = cache.get(RAMADAN_CACHE_KEY, 1)
    message = get_reminder_for_day(day)
    if not message or not message.strip():
        message = "A gentle reminder for this blessed month. 🌙"
    title = "🌙 Ramadan Reminder"
    push_data = {"type": "ramadan_reminder", "notification_type": "ramadan_reminder"}
    Notification.objects.create(
        recipient=user,
        sender=None,
        notification_type="system",
        message=message,
        metadata={"ramadan_reminder": True},
    )
    sent = 0
    for dt in user.device_tokens.all():
        if dt.token:
            send_push(dt.token, title, message, data=push_data, category_id="ramadan_reminder")
            sent += 1
    print(f"✅ Ramadan test push sent to user %s (%d device(s)). Have app in foreground to see top popup." % (user.username, sent))
    return {"username": user.username, "devices": sent}


# ============================================================
# 📿 Islamic life/business quote push (9:00 AM & 8:30 PM WAT)
# ============================================================
@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 120})
def send_islamic_quote_notification(self, run_slot="morning"):
    """
    Send one quote from the DB pool to all users with push tokens.
    run_slot: 'morning' (9:00 WAT) or 'evening' (20:30 WAT).
    Each quote is deleted after use — never repeated.
    """
    print("=" * 60)
    print(f"📿 ISLAMIC QUOTE ({run_slot}) starting")
    print("=" * 60)
    result = broadcast_islamic_quote(run_slot=run_slot)
    print(f"✅ Islamic quote task finished: {result}")
    return result


@shared_task
def send_islamic_quote_notification_test(username=None, user_id=None, run_slot="morning"):
    """Send the next pooled quote to one user (for testing)."""
    from network.models import IslamicQuote

    user = None
    if user_id:
        user = User.objects.filter(id=user_id).first()
    if not user and username:
        user = User.objects.filter(username=username).first()
    if not user:
        print("❌ No user found for username=%s user_id=%s" % (username, user_id))
        return

    from .islamic_quote_broadcast import pop_next_quote, SLOT_TITLES

    popped = pop_next_quote()
    if not popped:
        print("❌ Quote pool empty")
        return {"status": "pool_empty"}

    text, source, category = popped
    message = f"{text}\n— {source}" if source else text
    title = SLOT_TITLES.get(run_slot, SLOT_TITLES["morning"])
    push_data = {"type": "islamic_quote", "notification_type": "system", "run_slot": run_slot}

    Notification.objects.create(
        recipient=user,
        sender=None,
        notification_type="system",
        message=message,
        metadata={"islamic_quote": True, "run_slot": run_slot, "quote_category": category},
    )
    sent = 0
    for dt in user.device_tokens.all():
        if dt.token:
            send_push(dt.token, title, message, data=push_data, category_id="islamic_quote")
            sent += 1
    remaining = IslamicQuote.objects.count()
    print(f"✅ Test quote sent to {user.username} ({sent} device(s)). {remaining} quotes left.")
    return {"username": user.username, "devices": sent, "remaining_quotes": remaining}


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 30})
def broadcast_admin_post_task(self, post_id: int, sender_id: int):
    """Notify all active users when staff publishes a feed post."""
    from network.notifications.admin_post_broadcast import broadcast_admin_post_to_all_users

    result = broadcast_admin_post_to_all_users(post_id, sender_id)
    print(f"👑 Admin post broadcast complete: {result}")
    return result
