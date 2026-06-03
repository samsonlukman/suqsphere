"""Verify marketplace purchase before allowing product reviews."""
from network.models import CompletedPurchase, OrderItem

_ORDER_STATUSES_ALLOWING_REVIEW = ("Delivered", "Paid", "Shipped")


def user_may_review_product(user, product) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if product.seller_id == user.id:
        return False
    if CompletedPurchase.objects.filter(
        buyer=user,
        product=product,
        status="Completed",
    ).exists():
        return True
    return OrderItem.objects.filter(
        product=product,
        order__buyer=user,
        order__status__in=_ORDER_STATUSES_ALLOWING_REVIEW,
    ).exists()
