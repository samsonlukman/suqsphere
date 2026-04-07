"""
Broadcast a marketplace promo push to all active users with up to 4 product image URLs in the payload.
Expo shows one hero image on the notification; all four URLs are included for the client / future use.
"""
from django.contrib.auth import get_user_model

from network.models import Notification, Product
from network.notifications.service import _product_image_url
from network.notifications.utils import build_expo_push_payload, send_expo_push_batch

User = get_user_model()

DEFAULT_BODY = "Check out these items before they are sold out!"
DEFAULT_TITLE = "SuqSphere Market"


def _pick_products(product_ids=None):
    qs = (
        Product.objects.filter(is_active=True, moderation_removed=False, is_sold_out=False)
        .select_related("seller", "currency")
        .prefetch_related("images")
        .order_by("-is_featured", "-created_at")
    )
    if product_ids:
        products = list(qs.filter(pk__in=product_ids)[:4])
        if len(products) < len(product_ids):
            missing = set(product_ids) - {p.pk for p in products}
            raise ValueError(f"Some product IDs not found or not listable: {missing}")
        products.sort(key=lambda p: product_ids.index(p.pk))
        return products[:4]
    return list(qs[:4])


def run_market_promo_broadcast(dry_run=False, product_ids=None, body=None, push_title=None):
    """
    Create a Market Promo notification per active user and send Expo pushes (batched).
    Returns dict with counts.
    """
    body = body or DEFAULT_BODY
    push_title = push_title or DEFAULT_TITLE

    products = _pick_products(product_ids=product_ids)
    if not products:
        raise ValueError("No eligible products found (need active, not removed, in stock).")

    hero_image = _product_image_url(products[0].id)
    image_urls = [_product_image_url(p.id) for p in products]
    while len(image_urls) < 4:
        image_urls.append("")

    metadata = {
        "product_ids": [p.id for p in products],
        "image_urls": [u for u in image_urls if u],
        "push_title": push_title,
    }

    push_flat = {
        "product_ids": ",".join(str(p.id) for p in products),
        "notification_type": "market_promo",
        "type": "market_promo",
        "url": "market",
    }
    for i, url in enumerate(image_urls, start=1):
        if url:
            push_flat[f"image_url_{i}"] = url

    users_qs = User.objects.filter(is_active=True).prefetch_related("device_tokens")
    total_users = users_qs.count()
    notifications_created = 0
    payloads = []

    for user in users_qs:
        if dry_run:
            notifications_created += 1
            continue

        n = Notification.objects.create(
            recipient=user,
            sender=None,
            notification_type="market_promo",
            message=body,
            metadata=metadata,
            url="market",
        )
        notifications_created += 1

        data = {"notification_id": n.id, **push_flat}

        for dt in user.device_tokens.all():
            if not dt.token:
                continue
            payloads.append(
                build_expo_push_payload(
                    dt.token,
                    push_title,
                    body,
                    data=data,
                    image_url=hero_image,
                )
            )

        if len(payloads) >= 500:
            send_expo_push_batch(payloads, quiet=False)
            payloads = []

    if dry_run:
        return {
            "dry_run": True,
            "users": total_users,
            "notifications": notifications_created,
            "products": [p.id for p in products],
            "hero_image": hero_image,
        }

    if payloads:
        send_expo_push_batch(payloads, quiet=False)

    return {
        "dry_run": False,
        "users": total_users,
        "notifications": notifications_created,
        "products": [p.id for p in products],
        "hero_image": hero_image,
    }
