"""1448 Auctions — weekly nationwide lots. Isolated from the legacy /auctions Listing models."""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class AuctionWeek(models.Model):
    """One Tuesday sale, including the Wed–Mon run-up."""

    auction_date = models.DateField(unique=True, help_text="Tuesday (Africa/Lagos) when bidding is live.")
    submissions_open_at = models.DateTimeField()
    review_open_at = models.DateTimeField()
    preview_open_at = models.DateTimeField()
    bidding_open_at = models.DateTimeField()
    bidding_close_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-auction_date"]

    def __str__(self):
        return f"Auction week {self.auction_date}"


class AuctionLot(models.Model):
    CATEGORY_CHOICES = [
        ("electronics", "Electronics"),
        ("fashion", "Fashion"),
        ("home", "Home and furniture"),
        ("appliances", "Appliances"),
        ("other", "Other"),
    ]
    CONDITION_CHOICES = [
        ("new", "New"),
        ("like_new", "Like new"),
        ("good", "Good"),
        ("fair", "Fair — flaws disclosed"),
    ]
    FULFILMENT_CHOICES = [
        ("nationwide", "Nationwide delivery"),
        ("regional", "Selected states"),
        ("arranged", "Delivery arranged with winner"),
        ("pickup", "Collection only"),
    ]
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("under_review", "Under review"),
        ("info_required", "Information required"),
        ("approved", "Approved"),
        ("scheduled", "Scheduled"),
        ("rejected", "Rejected"),
        ("live", "Live"),
        ("sold", "Sold"),
        ("reserve_not_met", "Reserve not met"),
        ("cancelled", "Cancelled"),
        ("completed", "Auction completed"),
    ]
    PUBLIC_STATUSES = ("scheduled", "live", "sold", "reserve_not_met", "completed")

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auction_lots",
    )
    week = models.ForeignKey(
        AuctionWeek,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lots",
    )
    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, blank=True)
    description = models.TextField()
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, db_index=True)
    brand_model = models.CharField(max_length=160, blank=True)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    fulfilment = models.CharField(max_length=20, choices=FULFILMENT_CHOICES, default="arranged")
    delivery_notes = models.TextField(blank=True)
    collection_available = models.BooleanField(default=True)
    starting_bid = models.DecimalField(max_digits=12, decimal_places=2)
    reserve_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Confidential. Item does not sell below this amount.",
    )
    market_value = models.DecimalField(max_digits=12, decimal_places=2)
    market_value_evidence = models.TextField(blank=True)
    current_bid = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    bid_count = models.PositiveIntegerField(default=0)
    high_bidder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="auction_high_bids",
    )
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="draft", db_index=True)
    opens_at = models.DateTimeField(null=True, blank=True)
    closes_at = models.DateTimeField(null=True, blank=True)
    anti_snipe_seconds = models.PositiveIntegerField(default=120)
    is_demo = models.BooleanField(default=False)
    rejection_reason = models.TextField(blank=True)
    info_request = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["closes_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "category", "-created_at"]),
            models.Index(fields=["state", "status"]),
            models.Index(fields=["opens_at", "closes_at"]),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:150] or "lot"
            self.slug = base
        super().save(*args, **kwargs)
        if self.slug and not self.slug.endswith(f"-{self.pk}") and self.pk:
            self.slug = f"{slugify(self.title)[:150] or 'lot'}-{self.pk}"
            super().save(update_fields=["slug"])

    @property
    def display_bid(self):
        if self.current_bid and self.current_bid > 0:
            return self.current_bid
        return self.starting_bid

    def reserve_met(self):
        if self.reserve_price is None:
            return self.bid_count > 0
        return self.current_bid >= self.reserve_price and self.bid_count > 0


class AuctionLotImage(models.Model):
    ROLE_CHOICES = [
        ("hero", "Main product image"),
        ("angle", "Alternative angle"),
        ("condition", "Condition / details"),
        ("extra", "Additional"),
    ]
    lot = models.ForeignKey(AuctionLot, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="auction/lots/%Y/%m/")
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default="extra")
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "id"]


class AuctionBid(models.Model):
    lot = models.ForeignKey(AuctionLot, on_delete=models.CASCADE, related_name="bids")
    bidder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auction_bids",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    is_winning_at_close = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["lot", "-amount", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.amount} on {self.lot_id} by {self.bidder_id}"


class AuctionWatch(models.Model):
    lot = models.ForeignKey(AuctionLot, on_delete=models.CASCADE, related_name="watches")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auction_watches",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    notify_on_open = models.BooleanField(default=True)

    class Meta:
        unique_together = ("lot", "user")


class AuctionModerationEvent(models.Model):
    lot = models.ForeignKey(AuctionLot, on_delete=models.CASCADE, related_name="moderation_events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="auction_moderation_events",
    )
    action = models.CharField(max_length=40)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class AuctionSettlement(models.Model):
    """Winner payment hold. Does not mark success until wallet/escrow actually captures funds."""

    STATUS_CHOICES = [
        ("pending_payment", "Pending payment"),
        ("held", "Held in escrow"),
        ("released", "Released to seller"),
        ("refunded", "Refunded to buyer"),
        ("expired", "Payment window expired"),
    ]
    lot = models.OneToOneField(AuctionLot, on_delete=models.CASCADE, related_name="settlement")
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auction_purchases",
    )
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auction_sales",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="pending_payment")
    payment_deadline = models.DateTimeField()
    wallet_reference = models.CharField(max_length=255, blank=True)
    offer_round = models.PositiveSmallIntegerField(default=1)
    defaulted_buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="auction_defaulted_settlements",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def payment_open(self):
        return self.status == "pending_payment" and timezone.now() < self.payment_deadline


class AuctionBidderStatus(models.Model):
    """Conduct on the floor. Does not lock the rest of 1448."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auction_bidder_status",
    )
    unpaid_wins = models.PositiveSmallIntegerField(default=0)
    sit_out_until = models.DateTimeField(null=True, blank=True)
    floor_locked = models.BooleanField(default=False)
    locked_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"auction-status {self.user_id} unpaid={self.unpaid_wins} locked={self.floor_locked}"
