from django.contrib import admin
from django.contrib.admin import SimpleListFilter

from .models import Ileya26AccessCode, Ileya26DevRegistration, LagosRamsLocationLead, WaitlistEntry


class Ileya26CodePoolFilter(SimpleListFilter):
    title = "Code pool"
    parameter_name = "pool"

    def lookups(self, request, model_admin):
        return (
            ("unused", "Unused (not yet claimed)"),
            ("used", "Used (claimed)"),
        )

    def queryset(self, request, queryset):
        if self.value() == "unused":
            return queryset.filter(claimed_at__isnull=True)
        if self.value() == "used":
            return queryset.filter(claimed_at__isnull=False)
        return queryset


@admin.register(Ileya26AccessCode)
class Ileya26AccessCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "claimed_at", "registration_name", "registration_phone")
    list_filter = (Ileya26CodePoolFilter,)
    search_fields = ("code",)
    readonly_fields = ("code",)
    ordering = ("code",)

    @admin.display(description="Registrant")
    def registration_name(self, obj):
        reg = Ileya26DevRegistration.objects.filter(access_code=obj).only("full_name").first()
        return reg.full_name if reg else "—"

    @admin.display(description="Phone")
    def registration_phone(self, obj):
        reg = Ileya26DevRegistration.objects.filter(access_code=obj).only("phone_number").first()
        return reg.phone_number if reg else "—"


@admin.register(Ileya26DevRegistration)
class Ileya26DevRegistrationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "location", "phone_number", "livestock_tags", "access_code", "updated_at")
    list_filter = ("location",)
    search_fields = ("full_name", "phone_number", "orders", "livestock_tags", "access_code__code")
    readonly_fields = ("access_code", "created_at", "updated_at")
    ordering = ("-updated_at",)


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
