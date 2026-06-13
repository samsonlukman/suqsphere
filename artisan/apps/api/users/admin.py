from django.contrib import admin

from users.models import ArtisanAccount, LocalFCMToken, OTPCode


@admin.register(ArtisanAccount)
class ArtisanAccountAdmin(admin.ModelAdmin):
    list_display = ("user", "user_type", "phone_verified", "city", "updated_at")
    list_filter = ("user_type", "phone_verified")
    search_fields = ("user__email", "user__username")


@admin.register(LocalFCMToken)
class LocalFCMTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "platform", "last_seen_at", "created_at")
    search_fields = ("token", "user__email")


@admin.register(OTPCode)
class OTPCodeAdmin(admin.ModelAdmin):
    list_display = ("phone", "expires_at", "attempts", "consumed_at", "created_at")
    search_fields = ("phone",)
