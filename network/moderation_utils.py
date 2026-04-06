"""Feed filtering for blocks, moderation flags, and user-hidden items."""
from network.models import UserBlock, UserHiddenContent


def blocked_user_ids_for_feed(viewer):
    """Symmetric: neither user sees the other's content in feeds."""
    if not viewer or not getattr(viewer, "is_authenticated", False):
        return set()
    a = set(UserBlock.objects.filter(blocker=viewer).values_list("blocked_id", flat=True))
    b = set(UserBlock.objects.filter(blocked=viewer).values_list("blocker_id", flat=True))
    return a | b


def filter_posts_for_viewer(qs, viewer):
    qs = qs.filter(moderation_removed=False)
    if viewer and viewer.is_authenticated:
        b = blocked_user_ids_for_feed(viewer)
        if b:
            qs = qs.exclude(user_id__in=b)
        hidden = set(
            UserHiddenContent.objects.filter(user=viewer, content_type="post").values_list(
                "object_id", flat=True
            )
        )
        if hidden:
            qs = qs.exclude(id__in=hidden)
    return qs


def filter_reels_for_viewer(qs, viewer):
    qs = qs.filter(moderation_removed=False)
    if viewer and viewer.is_authenticated:
        b = blocked_user_ids_for_feed(viewer)
        if b:
            qs = qs.exclude(user_id__in=b)
        hidden = set(
            UserHiddenContent.objects.filter(user=viewer, content_type="reel").values_list(
                "object_id", flat=True
            )
        )
        if hidden:
            qs = qs.exclude(id__in=hidden)
    return qs


def filter_products_for_viewer(qs, viewer):
    qs = qs.filter(moderation_removed=False)
    if viewer and viewer.is_authenticated:
        b = blocked_user_ids_for_feed(viewer)
        if b:
            qs = qs.exclude(seller_id__in=b)
        hidden = set(
            UserHiddenContent.objects.filter(user=viewer, content_type="product").values_list(
                "object_id", flat=True
            )
        )
        if hidden:
            qs = qs.exclude(id__in=hidden)
    return qs


def filter_product_reviews_for_viewer(qs, viewer):
    qs = qs.filter(moderation_removed=False)
    if viewer and viewer.is_authenticated:
        b = blocked_user_ids_for_feed(viewer)
        if b:
            qs = qs.exclude(author_id__in=b)
        hidden = set(
            UserHiddenContent.objects.filter(user=viewer, content_type="product_review").values_list(
                "object_id", flat=True
            )
        )
        if hidden:
            qs = qs.exclude(id__in=hidden)
    return qs


def filter_service_reviews_for_viewer(qs, viewer):
    qs = qs.filter(moderation_removed=False)
    if viewer and viewer.is_authenticated:
        b = blocked_user_ids_for_feed(viewer)
        if b:
            qs = qs.exclude(reviewer_id__in=b)
        hidden = set(
            UserHiddenContent.objects.filter(user=viewer, content_type="service_review").values_list(
                "object_id", flat=True
            )
        )
        if hidden:
            qs = qs.exclude(id__in=hidden)
    return qs
