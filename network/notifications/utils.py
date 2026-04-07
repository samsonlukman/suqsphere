# network/notifications/utils.py
import json
import requests
import uuid


def _stringify_data(data):
    """Expo Push API requires all data payload values to be strings; non-strings cause 400."""
    return {k: str(v) if v is not None else "" for k, v in data.items()}


# Project brand color (hex without # for Expo). Used for notification accent on Android.
BRAND_COLOR_HEX = "4B3232"


def build_expo_push_payload(token, title, message, data=None, category_id=None, image_url=None):
    """
    Build a single Expo push message dict (for send_push or batch).
    All data values are stringified (Expo requires strings).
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
    return payload


def send_expo_push_batch(payloads, quiet=False):
    """
    Send up to 100 Expo messages per HTTP request (Expo batch API).
    `payloads` is a list of dicts from build_expo_push_payload.
    """
    if not payloads:
        return
    url = "https://exp.host/--/api/v2/push/send"
    chunk_size = 100
    for i in range(0, len(payloads), chunk_size):
        chunk = payloads[i : i + chunk_size]
        try:
            response = requests.post(url, json=chunk, timeout=60)
            if not response.ok:
                print(f"❌ Expo batch error {response.status_code}: {response.text[:500]}")
                response.raise_for_status()
            if not quiet:
                print(f"✅ Expo batch sent {len(chunk)} message(s) (chunk {i // chunk_size + 1})")
        except requests.RequestException as e:
            print(f"❌ Expo batch failed: {e}")
            if hasattr(e, "response") and e.response is not None:
                print(f"   Response: {e.response.status_code} {e.response.text[:500]}")


def send_push(token, title, message, data=None, category_id=None, image_url=None):
    """
    Sends a push notification via the Expo Push API.
    - image_url: optional; profile pic for social, product image for product notifications. Shows as large icon.
    - category_id: optional, e.g. "ramadan_reminder" for Post to SuqSphere action.
    - All data payload values are stringified (Expo requires strings; integers/None cause 400).
    """
    payload = build_expo_push_payload(token, title, message, data, category_id, image_url)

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
