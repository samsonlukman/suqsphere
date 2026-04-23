"""Who may use Embedly wallet payout / operator APIs (server-side only)."""
from __future__ import annotations

from django.conf import settings


def user_can_embedly_wallet_payout(user) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_staff", False) or getattr(user, "is_superuser", False):
        return True
    return user.pk in getattr(settings, "EMBEDLY_WALLET_PAYOUT_OPERATOR_USER_IDS", ())


def augment_user_api_dict(data: dict, user) -> dict:
    """Attach Embedly operator flags for login / resume / ``GET /api/user/``."""
    out = dict(data)
    out["is_staff"] = bool(getattr(user, "is_staff", False))
    out["is_superuser"] = bool(getattr(user, "is_superuser", False))
    out["can_embedly_wallet_payout"] = user_can_embedly_wallet_payout(user)
    return out
