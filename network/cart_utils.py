"""Helpers for grouping cart items by product origin state (logistics) and delivery pricing."""
from collections import defaultdict
from decimal import Decimal
from typing import Optional

from network.suqsphere_shirt import is_suqsphere_shirt_product

# Soft minimum for interstate orders (warning only; checkout is never blocked)
MIN_INTERSTATE_ORDER_SOFT = Decimal("20000")


def group_cart_items_by_state(cart_items):
    """
    Group CartItem instances by product.state.

    cart_items: iterable of CartItem (product should be select_related).

    Returns a list of dicts, sorted by state_code:
      state_code, state_label, items (list of CartItem), subtotal (Decimal)
    """
    buckets = defaultdict(list)
    for ci in cart_items:
        code = (getattr(ci.product, "state", None) or "").strip() or "UNKNOWN"
        buckets[code].append(ci)

    result = []
    for state_code in sorted(buckets.keys()):
        items = buckets[state_code]
        p0 = items[0].product
        label = p0.get_state_display() if hasattr(p0, "get_state_display") else state_code
        subtotal = sum(
            Decimal(str(i.product.price)) * i.quantity for i in items
        )
        result.append(
            {
                "state_code": state_code,
                "state_label": label,
                "items": items,
                "subtotal": subtotal,
            }
        )
    return result


def cart_has_other_states_than(cart, product):
    """True if cart already has line items from a different state than this product."""
    new_state = getattr(product, "state", None)
    return cart.items.exclude(product_id=product.id).exclude(
        product__state=new_state
    ).exists()


def _count_distinct_sellers(cart_items):
    return len({ci.product.seller_id for ci in cart_items})


def delivery_fee_for_group(num_sellers: int, is_interstate: bool) -> Decimal:
    """
    Same state: 1 seller → ₦3,000; 2+ sellers → ₦1,000 + ₦2,000 each additional seller.
    Interstate: 1 seller → ₦10,000; 2+ → ₦10,000 + ₦8,000 each additional seller.
    """
    if num_sellers < 1:
        return Decimal("0")
    if is_interstate:
        if num_sellers == 1:
            return Decimal("10000")
        return Decimal("10000") + Decimal("8000") * (num_sellers - 1)
    if num_sellers == 1:
        return Decimal("3000")
    return Decimal("1000") + Decimal("2000") * (num_sellers - 1)


def is_interstate_delivery(buyer_state: Optional[str], group_state_code: str) -> bool:
    """True if buyer state differs from product origin state (or buyer state unknown → treat as interstate for pricing)."""
    g = (group_state_code or "").strip()
    if g in ("", "UNKNOWN"):
        return True
    if not buyer_state or not str(buyer_state).strip():
        return True
    a = str(buyer_state).strip().upper()
    b = g.upper()
    return a != b


def group_is_only_suqsphere_shirts(items) -> bool:
    """Delivery fee is waived when every line in the state group is the SuqSphere Shirt listing."""
    if not items:
        return False
    return all(is_suqsphere_shirt_product(getattr(i, "product", None)) for i in items)


def interstate_order_warning(subtotal: Decimal, is_interstate: bool) -> str | None:
    """Soft warning only; never blocks checkout."""
    if not is_interstate or subtotal >= MIN_INTERSTATE_ORDER_SOFT:
        return None
    return (
        f"Add more items to reach ₦{MIN_INTERSTATE_ORDER_SOFT:,.0f} for better delivery value."
    )


def compute_cart_pricing(user, cart_items):
    """
    Full cart pricing: groups with subtotal, delivery_fee, order_total, is_interstate, warning.

    Returns dict:
      groups: list of dicts (items key still CartItem list for callers that create orders)
      grand_total: Decimal (sum of order_total)
      items_subtotal: Decimal (products only)
    """
    raw_groups = group_cart_items_by_state(cart_items)
    buyer_state = getattr(user, "state", None) or None
    if isinstance(buyer_state, str):
        buyer_state = buyer_state.strip() or None

    items_subtotal = sum(
        Decimal(str(i.product.price)) * i.quantity for i in cart_items
    ) if cart_items else Decimal("0")

    enriched = []
    grand_total = Decimal("0")

    for g in raw_groups:
        items = g["items"]
        sub = g["subtotal"]
        n_sellers = _count_distinct_sellers(items)
        interstate = is_interstate_delivery(buyer_state, g["state_code"])
        if group_is_only_suqsphere_shirts(items):
            fee = Decimal("0")
            warn = None
        else:
            fee = delivery_fee_for_group(n_sellers, interstate)
            warn = interstate_order_warning(sub, interstate)
        order_total = sub + fee
        grand_total += order_total
        enriched.append(
            {
                "state_code": g["state_code"],
                "state_label": g["state_label"],
                "items": items,
                "subtotal": sub,
                "delivery_fee": fee,
                "is_interstate": interstate,
                "warning": warn,
                "order_total": order_total,
            }
        )

    return {
        "groups": enriched,
        "grand_total": grand_total,
        "items_subtotal": items_subtotal,
        "buyer_state": buyer_state,
    }
