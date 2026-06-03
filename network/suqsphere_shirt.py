"""SuqSphere Shirt — single listing with fixed size/color options and special cart rules."""

from __future__ import annotations

SHIRT_TITLE_CANONICAL = "suqsphere shirt"

ALLOWED_SHIRT_SIZES = frozenset({"L", "XL"})
ALLOWED_SHIRT_COLORS = frozenset({"green", "yellow", "brown"})


def is_suqsphere_shirt_product(product) -> bool:
    if product is None:
        return False
    t = (getattr(product, "title", None) or "").strip().lower()
    return t == SHIRT_TITLE_CANONICAL


def normalize_shirt_size(raw) -> str:
    if raw is None:
        return ""
    s = str(raw).strip().upper()
    if s == "L":
        return "L"
    if s == "XL":
        return "XL"
    return ""


def normalize_shirt_color(raw) -> str:
    if raw is None:
        return ""
    s = str(raw).strip().lower()
    if s == "blue":
        s = "green"
    if s in ALLOWED_SHIRT_COLORS:
        return s
    return ""


def suqsphere_shirt_cart_validation_error(cart_items) -> str | None:
    """Return user-visible error if any SuqSphere Shirt line is missing size/color."""
    for ci in cart_items:
        if not is_suqsphere_shirt_product(getattr(ci, "product", None)):
            continue
        sz = (getattr(ci, "shirt_size", None) or "").strip()
        col = (getattr(ci, "shirt_color", None) or "").strip().lower()
        if col == "blue":
            col = "green"
        if sz not in ALLOWED_SHIRT_SIZES or col not in ALLOWED_SHIRT_COLORS:
            return (
                "Each SuqSphere Shirt needs size (L or XL) and color (Green, Yellow, or Brown). "
                "Remove the line and add it again from the product page."
            )
    return None
