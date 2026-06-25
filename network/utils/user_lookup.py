"""Restrict bulk user lookup to socially connected accounts."""
from django.contrib.auth import get_user_model

from network.models import Follow

User = get_user_model()


def _context_user_connection_ids(context_user_id: int) -> set[int]:
    following = set(
        Follow.objects.filter(follower_id=context_user_id).values_list(
            "following_id", flat=True
        )
    )
    followers = set(
        Follow.objects.filter(following_id=context_user_id).values_list(
            "follower_id", flat=True
        )
    )
    friends = following & followers
    return following | followers | friends


def filter_allowed_user_ids(
    requester,
    candidate_ids: list[int],
    *,
    context_user_id: int | None = None,
) -> set[int]:
    """
    Return subset of candidate_ids the requester may resolve via users_by_ids.

    Allowed without context: self, follow either direction, shared conversation.
    With context_user_id: also IDs listed on that user's followers/following/friends
    (same sets exposed on GET /api/profile/<id>/).
    """
    if not candidate_ids:
        return set()

    candidates = set(candidate_ids)
    allowed: set[int] = set()

    if requester.pk in candidates:
        allowed.add(requester.pk)

    allowed.update(
        Follow.objects.filter(
            follower=requester, following_id__in=candidates
        ).values_list("following_id", flat=True)
    )
    allowed.update(
        Follow.objects.filter(
            following=requester, follower_id__in=candidates
        ).values_list("follower_id", flat=True)
    )
    allowed.update(
        User.objects.filter(
            id__in=candidates,
            conversations__participants=requester,
        )
        .distinct()
        .values_list("id", flat=True)
    )

    if context_user_id is not None:
        if User.objects.filter(pk=context_user_id).exists():
            context_connections = _context_user_connection_ids(context_user_id)
            allowed.update(candidates & context_connections)

    return allowed
