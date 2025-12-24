from celery import shared_task
import requests
import openai
import os
from dotenv import load_dotenv
from datetime import timedelta
from django.utils import timezone
from network.models import User
from .service import NotificationService
from network.models import Product
from network.notifications.utils import send_push


load_dotenv()


# ============================================================
# 🌅 Daily AI Motivation Task
# ============================================================
@shared_task
def send_ai_motivation_notifications():
    """Send motivational AI messages to all users at 9 AM daily."""
    print("=" * 80)
    print("🌅 DAILY AI TASK: Starting AI motivation notifications")
    print("=" * 80)
    
    users = User.objects.all()
    user_count = users.count()
    print(f"📊 Total users to process: {user_count}")
    
    for index, user in enumerate(users, 1):
        try:
            print(f"\n[{index}/{user_count}] Processing user: {user.username} (ID: {user.id})")
            
            prompt = (
                f"Write a short, gentle motivational or reflective message for {user.username} "
                f"about productivity, peace, or balance in life from the Qur'an and Sunnah."
            )

            print(f"  🤖 Generating AI message...")
            response = openai.ChatCompletion.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
            )
            ai_message = response.choices[0].message["content"].strip()
            print(f"  ✅ AI message generated: {ai_message[:50]}...")

            # Save to Notification model
            NotificationService.create(
                recipient=user,
                notification_type="ai_daily",
                message=ai_message,
            )
            print(f"  ✅ Notification saved to database")

            # Send Expo push to all device tokens
            device_tokens = user.device_tokens.all()
            token_count = device_tokens.count()
            print(f"  📱 Found {token_count} device token(s)")
            
            for token_obj in device_tokens:
                if token_obj.token:
                    send_push(token_obj.token, "🌅 Morning Motivation", ai_message)
                    print(f"  ✅ Push notification sent to device: {token_obj.token[:20]}...")
            
            print(f"  ✅ Completed processing user: {user.username}")

        except Exception as e:
            print(f"  ⚠️ ERROR sending AI message to {user.username}: {str(e)}")
            import traceback
            print(f"  📋 Traceback: {traceback.format_exc()}")
    
    print("\n" + "=" * 80)
    print(f"✅ DAILY AI TASK COMPLETED: Processed {user_count} users")
    print("=" * 80 + "\n")


# ============================================================
# 🛍️ Daily Market Update Task
# ============================================================
@shared_task
def send_market_update_notifications():
    """Send marketplace updates to all users at 12 PM daily."""
    users = User.objects.all()
    since = timezone.now() - timedelta(hours=24)
    recent_products = Product.objects.filter(created_at__gte=since).order_by("-created_at")[:5]
    
    print(f"🛍️ Starting market update notifications for {users.count()} users...")
    print(f"   Found {recent_products.count()} recent products")

    for user in users:
        try:
            if recent_products.exists():
                product_titles = ", ".join([p.title for p in recent_products])
                market_msg = f"🛍️ See what other Muslims are selling today: {product_titles}."
            else:
                market_msg = "🛍️ Discover what Muslims are buying and selling around you today!"

            # Save to Notification model
            NotificationService.create(
                recipient=user,
                notification_type="daily_market_update",
                message=market_msg,
            )

            # Send Expo push to all device tokens
            device_tokens = user.device_tokens.all()
            for token_obj in device_tokens:
                if token_obj.token:
                    send_push(token_obj.token, "🛍️ SuqSphere Market", market_msg)

        except Exception as e:
            print(f"⚠️ Error sending market update to {user.username}: {e}")
    
    print(f"✅ Completed market update notifications for {users.count()} users")
