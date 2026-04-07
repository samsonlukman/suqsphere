from django.db import models


class WaitlistEntry(models.Model):
    class Location(models.TextChoices):
        ILORIN = "ilorin", "Ilorin"
        OSOGBO = "osogbo", "Osogbo"
        IBADAN = "ibadan", "Ibadan"
        LAGOS = "lagos", "Lagos"

    full_name = models.CharField(max_length=200)
    email = models.EmailField(max_length=254)
    phone_number = models.CharField(max_length=32)
    location = models.CharField(
        max_length=32,
        choices=Location.choices,
        default=Location.ILORIN,
    )
    # Livestock — 0 means not ordering that item (users can order ram + cow together)
    ram_quantity = models.PositiveIntegerField(default=0)
    cow_quantity = models.PositiveIntegerField(default=0)
    # Food — free text for listed staples; optional extra line for items not on the list
    food_items = models.TextField(
        blank=True,
        help_text="Rice, beans, dates, corn, ginger — describe what you need",
    )
    food_custom = models.TextField(
        blank=True,
        help_text="Anything else not listed above",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Waitlist entry"
        verbose_name_plural = "Waitlist entries"

    def __str__(self):
        parts = []
        if self.ram_quantity:
            parts.append(f"{self.ram_quantity} ram(s)")
        if self.cow_quantity:
            parts.append(f"{self.cow_quantity} cow(s)")
        if self.food_items or self.food_custom:
            parts.append("food")
        summary = ", ".join(parts) if parts else "—"
        return f"{self.full_name} — {summary} ({self.location})"
