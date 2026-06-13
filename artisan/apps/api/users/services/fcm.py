from django.apps import apps
from django.conf import settings


def uses_suqsphere_user() -> bool:
    return getattr(settings, "AUTH_USER_MODEL", "auth.User") == "network.User"


def uses_suqsphere_push_tokens() -> bool:
    return uses_suqsphere_user() and apps.is_installed("network")


def save_push_token(user, token: str, platform: str) -> tuple[object, bool]:
    if uses_suqsphere_push_tokens():
        from network.models import DeviceToken

        obj, created = DeviceToken.objects.update_or_create(
            token=token,
            defaults={"user": user, "device_name": platform},
        )
        return obj, created

    from users.models import LocalFCMToken

    obj, created = LocalFCMToken.objects.update_or_create(
        token=token,
        defaults={"user": user, "platform": platform},
    )
    return obj, created


def delete_push_token(user, token: str) -> bool:
    if uses_suqsphere_push_tokens():
        from network.models import DeviceToken

        deleted, _ = DeviceToken.objects.filter(user=user, token=token).delete()
        return bool(deleted)

    from users.models import LocalFCMToken

    deleted, _ = LocalFCMToken.objects.filter(user=user, token=token).delete()
    return bool(deleted)


def push_token_response(obj, created: bool, platform: str) -> dict:
    if uses_suqsphere_push_tokens():
        return {
            "token": obj.token,
            "platform": obj.device_name or platform,
            "created": created,
        }
    return {
        "token": obj.token,
        "platform": obj.platform,
        "created": created,
    }
