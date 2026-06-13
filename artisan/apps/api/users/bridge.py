"""Map SuqSphere network.User (+ optional ArtisanProfile) to Artisan API profile shape."""

from __future__ import annotations

from django.contrib.auth import get_user_model

from users.models import ArtisanAccount

User = get_user_model()


def user_full_name(user) -> str:
    name = f"{user.first_name} {user.last_name}".strip()
    return name or user.username


def split_full_name(full_name: str) -> tuple[str, str]:
    parts = full_name.strip().split(None, 1)
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]


def get_city(user) -> str:
    account = getattr(user, "artisan_account", None)
    if account and account.city:
        return account.city
    artisan_profile = getattr(user, "artisan_profile", None)
    if artisan_profile is not None:
        return artisan_profile.city or ""
    return ""


def avatar_url(user, request=None) -> str | None:
    if not getattr(user, "profile_pics", None):
        return None
    if request is not None:
        return request.build_absolute_uri(user.profile_pics.url)
    return user.profile_pics.url


def get_or_create_artisan_account(user, *, user_type: str | None = None) -> ArtisanAccount:
    defaults: dict = {}
    if user_type:
        defaults["user_type"] = user_type
    account, _ = ArtisanAccount.objects.get_or_create(
        user=user,
        defaults=defaults or {"user_type": ArtisanAccount.UserType.CLIENT},
    )
    return account


def serialize_profile(user, request=None) -> dict:
    account = get_or_create_artisan_account(user)
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "full_name": user_full_name(user),
        "user_type": account.user_type,
        "phone": getattr(user, "phone_number", None) or account.phone or "",
        "phone_verified": account.phone_verified,
        "avatar": avatar_url(user, request),
        "state": getattr(user, "state", None) or "",
        "city": get_city(user),
        "area": account.area or "",
        "lat": account.lat,
        "lng": account.lng,
        "verified": getattr(user, "verified", False),
        "country": getattr(user, "country", "Nigeria") or "Nigeria",
        "created_at": account.created_at.isoformat(),
        "updated_at": account.updated_at.isoformat(),
    }


def update_profile(user, data: dict, request=None) -> dict:
    account = get_or_create_artisan_account(user)
    user_fields: list[str] = []
    account_fields: list[str] = []

    if "full_name" in data:
        first, last = split_full_name(data["full_name"])
        user.first_name = first
        user.last_name = last
        user_fields.extend(["first_name", "last_name"])

    if "phone" in data:
        if hasattr(user, "phone_number"):
            user.phone_number = data["phone"]
            user_fields.append("phone_number")
        account.phone = data["phone"]
        account_fields.append("phone")

    if "avatar" in data and hasattr(user, "profile_pics"):
        user.profile_pics = data["avatar"]
        user_fields.append("profile_pics")

    if "state" in data and hasattr(user, "state"):
        user.state = data["state"]
        user_fields.append("state")

    if "user_type" in data:
        account.user_type = data["user_type"]
        account_fields.append("user_type")

    for field in ("area", "lat", "lng"):
        if field in data:
            setattr(account, field, data[field])
            account_fields.append(field)

    if "city" in data:
        account.city = data["city"]
        account_fields.append("city")
        artisan_profile = getattr(user, "artisan_profile", None)
        if artisan_profile is not None:
            artisan_profile.city = data["city"]
            artisan_profile.save(update_fields=["city"])

    if user_fields:
        user.save(update_fields=user_fields)
    if account_fields:
        account.save(update_fields=account_fields + ["updated_at"])

    return serialize_profile(user, request)
