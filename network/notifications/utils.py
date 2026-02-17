# network/notifications/utils.py
import json
import requests
import uuid

def _stringify_data(data):
    """Expo Push API requires all data payload values to be strings; non-strings cause 400."""
    return {k: str(v) if v is not None else "" for k, v in data.items()}


# Project brand color (hex without # for Expo). Used for notification accent on Android.
BRAND_COLOR_HEX = "4B3232"


def send_push(token, title, message, data=None, category_id=None, image_url=None):
    """
    Sends a push notification via the Expo Push API.
    - image_url: optional; profile pic for social, product image for product notifications. Shows as large icon.
    - category_id: optional, e.g. "ramadan_reminder" for Post to SuqSphere action.
    - All data values are stringified (Expo requires strings; integers/None cause 400).
    """
    data = dict(data or {})
    data.setdefault("push_id", str(uuid.uuid4()))
    data = _stringify_data(data)
    payload = {
        "to": token,
        "sound": "default",
        "title": title,
        "body": message,
        "data": data,
        "priority": "high",
        "channelId": "suqsphere-push",
        "ttl": 3600,
    }
    if image_url:
        payload["image"] = image_url
    if category_id:
        payload["categoryId"] = category_id
    payload["android"] = {
        "channelId": "suqsphere-push",
        "priority": "high",
        "visibility": "public",
    }

    def _do_send():
        response = requests.post(
            "https://exp.host/--/api/v2/push/send",
            json=payload,
            timeout=25,
        )
        if not response.ok:
            print(f"❌ Expo push error {response.status_code}: {response.text}")
            print(f"   Payload sent: {json.dumps(payload, default=str)}")
            response.raise_for_status()
        return response

    try:
        _do_send()
        print(f"✅ Push sent successfully to {token[:20]}...")
    except requests.RequestException as e:
        # Retry once on timeout; exp.host can be slow
        if "timed out" in str(e).lower() or "timeout" in str(e).lower():
            try:
                _do_send()
                print(f"✅ Push sent successfully to {token[:20]}... (retry)")
            except requests.RequestException as e2:
                print(f"❌ Failed to send push (retry): {e2}")
                if hasattr(e2, "response") and e2.response is not None:
                    print(f"   Response: {e2.response.status_code} {e2.response.text}")
        else:
            print(f"❌ Failed to send push: {e}")
            if hasattr(e, "response") and e.response is not None:
                print(f"   Response: {e.response.status_code} {e.response.text}")
                print(f"   Payload sent: {json.dumps(payload, default=str)}")




"""
import requests
from project4.celery import app  # import your celery instance

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"


# ============================================================
# 📱 Celery Task for Push Notification
# ============================================================
@app.task(bind=True, max_retries=3, default_retry_delay=5)
def send_push_task(self, expo_token, title, body, data=None):
    #Send Expo push notification asynchronously via Celery
    message = {
        "to": expo_token,
        "sound": "default",
        "title": title,
        "body": body,
        "data": data or {},
    }
    headers = {"Content-Type": "application/json"}

    try:
        print(f"📩 Sending push to {expo_token} with title '{title}'")
        response = requests.post(EXPO_PUSH_URL, json=message, headers=headers)
        response.raise_for_status()
        print(f"✅ Push sent to {expo_token[:10]}...: {response.text}")
    except Exception as exc:
        print(f"❌ Push error for token {expo_token}: {exc}")
        raise self.retry(exc=exc)  # Retry if fails

"""