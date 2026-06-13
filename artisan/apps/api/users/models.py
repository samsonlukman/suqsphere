from django.conf import settings
from django.db import models


class ArtisanAccount(models.Model):
    """Artisan-specific fields on top of SuqSphere network.User (or auth.User in tests)."""

    class UserType(models.TextChoices):
        CLIENT = "client", "Client"
        EXPERT = "expert", "Expert"
        ADMIN = "admin", "Admin"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="artisan_account",
    )
    user_type = models.CharField(
        max_length=16,
        choices=UserType.choices,
        default=UserType.CLIENT,
    )
    phone = models.CharField(max_length=20, blank=True, db_index=True)
    phone_verified = models.BooleanField(default=False)
    city = models.CharField(max_length=100, blank=True)
    area = models.CharField(max_length=100, blank=True)
    lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users_artisan_account"

    def __str__(self):
        return f"{self.user_id} ({self.user_type})"


class LocalFCMToken(models.Model):
    """Fallback push token store when network.DeviceToken is unavailable (tests / standalone)."""

    class Platform(models.TextChoices):
        IOS = "ios", "iOS"
        ANDROID = "android", "Android"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="artisan_local_fcm_tokens",
    )
    token = models.CharField(max_length=512, unique=True)
    platform = models.CharField(max_length=16, choices=Platform.choices)
    last_seen_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "users_local_fcm_token"


class OTPCode(models.Model):
    phone = models.CharField(max_length=20, db_index=True)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["phone", "created_at"]),
        ]

    @property
    def is_expired(self) -> bool:
        from django.utils import timezone

        return timezone.now() >= self.expires_at

    def __str__(self):
        return f"OTP {self.phone} ({'consumed' if self.consumed_at else 'active'})"
