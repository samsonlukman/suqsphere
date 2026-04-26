from django.contrib import admin

from .models import LagosRamsLocationLead, WaitlistEntry


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "email",
        "phone_number",
        "location",
        "ram_quantity",
        "cow_quantity",
        "has_food",
        "created_at",
    )
    list_filter = ("location", "created_at")
    search_fields = ("full_name", "email", "phone_number", "food_items", "food_custom", "notes")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)

    @admin.display(boolean=True, description="Food")
    def has_food(self, obj):
        return bool((obj.food_items or "").strip() or (obj.food_custom or "").strip())


@admin.register(LagosRamsLocationLead)
class LagosRamsLocationLeadAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone_number", "area", "created_at")
    list_filter = ("area", "created_at")
    search_fields = ("full_name", "phone_number", "area")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
