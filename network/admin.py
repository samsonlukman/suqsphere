from django.contrib import admin
from .models import *

# Register your models here.
admin.site.register(LibraryImage)
admin.site.register(SharePost)
admin.site.register(GroupShare)


@admin.register(CommunityBotAccount)
class CommunityBotAccountAdmin(admin.ModelAdmin):
    list_display = ("user", "is_active", "display_order", "created_at")
    list_filter = ("is_active",)
    search_fields = ("user__username", "user__first_name", "user__last_name")
    ordering = ("display_order",)


@admin.register(CommunityScheduledPost)
class CommunityScheduledPostAdmin(admin.ModelAdmin):
    list_display = ("author", "slot", "scheduled_at", "status", "published_post")
    list_filter = ("status", "slot", "scheduled_at")
    search_fields = ("content", "author__user__username")
    readonly_fields = ("published_post", "error_message", "created_at")
    ordering = ("-scheduled_at",)


@admin.register(VolunteerApplication)
class VolunteerApplicationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "location", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("full_name", "email", "location", "motivation")
    readonly_fields = ("created_at", "updated_at", "ip_address")
    ordering = ("-created_at",)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'embedly_va_account',
        'verified',
        'verification_level',
        'date_joined',
        'is_active',
    )
    list_filter = ('verified', 'verification_level', 'is_active', 'is_staff', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'embedly_virtual_account_number')
    readonly_fields = (
        'verified_at',
        'embedly_customer_id',
        'embedly_wallet_id',
        'embedly_currency_id',
        'embedly_virtual_account_number',
        'embedly_virtual_bank_code',
        'embedly_virtual_bank_name',
        'embedly_wallet_provisioned_at',
        'embedly_last_error',
        'embedly_registered_email',
        'embedly_registered_phone',
    )
    fieldsets = (
        ('Basic Information', {
            'fields': ('username', 'email', 'first_name', 'last_name', 'password')
        }),
        ('Profile', {
            'fields': ('profile_pics', 'about', 'phone_number', 'state', 'country')
        }),
        ('Embedly wallet (virtual account)', {
            'description': 'Populated by staging/provision API. Registered email/phone are values sent to Embedly (may be synthetic on staging).',
            'fields': (
                'embedly_customer_id',
                'embedly_wallet_id',
                'embedly_currency_id',
                'embedly_virtual_account_number',
                'embedly_virtual_bank_code',
                'embedly_virtual_bank_name',
                'embedly_registered_email',
                'embedly_registered_phone',
                'embedly_wallet_provisioned_at',
                'embedly_last_error',
            ),
        }),
        ('Verification', {
            'fields': ('verified', 'verified_at', 'verification_level')
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined')
        }),
    )

    @admin.display(description='Embedly VA')
    def embedly_va_account(self, obj):
        n = (obj.embedly_virtual_account_number or '').strip()
        if not n:
            return '—'
        bank = (obj.embedly_virtual_bank_name or '').strip()
        return f"{n} ({bank})" if bank else n
    
    def save_model(self, request, obj, form, change):
        # Set verified_at timestamp when verification status changes
        if change and 'verified' in form.changed_data and obj.verified and not obj.verified_at:
            from django.utils import timezone
            obj.verified_at = timezone.now()
        elif change and 'verified' in form.changed_data and not obj.verified:
            obj.verified_at = None
        super().save_model(request, obj, form, change)
admin.site.register(PostImage)
admin.site.register(Announcement)
admin.site.register(AnnouncementPostImage)
admin.site.register(ForumTopicImage)
admin.site.register(LibraryCategory)
admin.site.register(LibraryDocument)
admin.site.register(Video)
admin.site.register(FavoriteDocument)
admin.site.register(FavoriteVideo)
admin.site.register(GroupPostImage)
admin.site.register(ForumPost)
admin.site.register(ForumTopic)
admin.site.register(Follow)
admin.site.register(Post)
admin.site.register(Friend)

@admin.register(FriendRequest)
class FriendRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'requester', 'requested', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('requester__username', 'requested__username')
    readonly_fields = ('created_at', 'updated_at')

admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(Comment)
admin.site.register(Like)
admin.site.register(Sad)
admin.site.register(Love)
admin.site.register(Haha)
admin.site.register(Shock)
admin.site.register(CommentLike)

# Reels Models
@admin.register(Reel)
class ReelAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'caption_preview', 'duration', 'timestamp', 'total_likes', 'total_comments')
    list_filter = ('timestamp',)
    search_fields = ('caption', 'user__username')
    readonly_fields = ('timestamp',)
    date_hierarchy = 'timestamp'
    
    def caption_preview(self, obj):
        return obj.caption[:50] + '...' if obj.caption and len(obj.caption) > 50 else (obj.caption or '')
    caption_preview.short_description = 'Caption'
    
    def total_likes(self, obj):
        return obj.reel_likes.count()
    total_likes.short_description = 'Likes'
    
    def total_comments(self, obj):
        return obj.reel_comments.count()
    total_comments.short_description = 'Comments'

admin.site.register(ReelLike)
admin.site.register(ReelView)
admin.site.register(ReelComment)

admin.site.register(GroupCategory)
admin.site.register(Group)
admin.site.register(GroupPost)
admin.site.register(GroupComment)
admin.site.register(GroupLike)
admin.site.register(GroupSad)
admin.site.register(GroupLove)
admin.site.register(GroupHaha)
admin.site.register(GroupShock)
admin.site.register(Listing)
admin.site.register(Category)
admin.site.register(auctions_Comment)
admin.site.register(Bid)
admin.site.register(Currency)
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'seller',
        'price',
        'currency',
        'category',
        'country',
        'state',
        'city',
        'address_line1',
        'weight',
        'is_active',
        'is_featured',
        'poor',
        'is_sold_out',
        'stock_quantity',
    )
    list_filter = ('is_active', 'is_featured', 'poor', 'category', 'currency', 'country', 'state')
    search_fields = ('title', 'description', 'state', 'city', 'address_line1', 'country', 'category', 'seller__username', 'weight')
    prepopulated_fields = {'title': ('description',)}
    readonly_fields = ('is_sold_out',)
    fieldsets = (
        ('Product Information', {
            'fields': ('title', 'description', 'price', 'currency', 'category', 'stock_quantity', 'weight')
        }),
        ('Location & Address', {
            'fields': ('country', 'state', 'city', 'address_line1', 'address_line2', 'postal_code')
        }),
        ('Status', {
            'fields': ('is_active', 'is_featured', 'poor', 'is_sold_out')
        }),
        ('Ownership', {
            'fields': ('seller',)
        }),
    )


class OrderItemInline(admin.TabularInline):
    """Inline to show order items on the Order admin page."""
    model = OrderItem
    raw_id_fields = ('product',)
    extra = 0
    readonly_fields = ('price_at_purchase',)

# 2. ModelAdmin for Primary Models
# These classes customize the list view and detail view of each model.
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'buyer', 'state', 'status', 'total_amount', 'created_at', 'delivery_type')
    list_filter = ('status', 'created_at', 'order_currency')
    search_fields = ('buyer__username', 'flutterwave_tx_ref', 'delivery_type')
    inlines = [OrderItemInline]
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Order Details', {
            'fields': ('buyer', 'state', 'status', 'total_amount', 'order_currency', 'flutterwave_tx_ref', 'delivery_type')
        }),
        ('Timestamps', {
            'fields': ('created_at',)
        }),
    )

@admin.register(ManualDelivery)
class ManualDeliveryAdmin(admin.ModelAdmin):
    list_display = (
        'reference',
        'user',
        'full_name',
        'email',
        'phone_number',
        'total_items',
        'total_amount',
        'status',
        'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = ('reference', 'user__username', 'email', 'phone_number')
    readonly_fields = ('created_at', 'reference', 'total_amount', 'total_items')  # status removed here
    ordering = ('-created_at',)

    fieldsets = (
        ('Customer Information', {
            'fields': ('user', 'full_name', 'email', 'phone_number'),
        }),
        ('Order Details', {
            'fields': ('total_items', 'total_amount', 'reference'),
        }),
        ('Status & Timestamp', {
            'fields': ('status', 'created_at'),
        }),
    )


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at', 'updated_at')
    search_fields = ('user__username',)

admin.site.register(CartItem)
# 3. Registering the remaining simple models
admin.site.register(MarketComment)
admin.site.register(MarketImage)
admin.site.register(Review)
admin.site.register(DeviceToken)
admin.site.register(Notification)


@admin.register(IslamicQuote)
class IslamicQuoteAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "short_text", "source", "created_at")
    list_filter = ("category",)
    search_fields = ("text", "source")
    ordering = ("id",)

    @admin.display(description="Text")
    def short_text(self, obj):
        return (obj.text[:80] + "…") if len(obj.text) > 80 else obj.text
admin.site.register(CompletedPurchase)

# Services Marketplace Models
@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created_at')
    search_fields = ('name',)
    list_filter = ('created_at',)

@admin.register(Gig)
class GigAdmin(admin.ModelAdmin):
    list_display = ('title', 'client', 'category', 'budget', 'currency', 'status', 'created_at', 'deadline')
    list_filter = ('status', 'category', 'created_at', 'currency')
    search_fields = ('title', 'description', 'client__username', 'required_skills')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'

@admin.register(GigApplication)
class GigApplicationAdmin(admin.ModelAdmin):
    list_display = ('gig', 'freelancer', 'proposed_price', 'status', 'created_at')
    list_filter = ('status', 'created_at', 'policy_accepted')
    search_fields = ('gig__title', 'freelancer__username', 'proposal_message')
    readonly_fields = ('created_at', 'updated_at', 'policy_accepted_at')

admin.site.register(PlatformPolicyAcceptance)
admin.site.register(FraudReport)
admin.site.register(EscrowTransaction)

# Artisans
@admin.register(ArtisanSkill)
class ArtisanSkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'created_at')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(ArtisanCustomSkill)
class ArtisanCustomSkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'profile', 'status', 'created_at', 'reviewed_at')
    list_filter = ('status',)
    search_fields = ('name', 'profile__user__username')
    actions = ('approve_and_add_to_official_list', 'reject_suggestion')

    @admin.action(description='Approve — add to official catalog and artisan profile')
    def approve_and_add_to_official_list(self, request, queryset):
        from network.artisan_skill_utils import approve_custom_skill

        count = 0
        for row in queryset.filter(status=ArtisanCustomSkill.STATUS_PENDING):
            approve_custom_skill(row)
            count += 1
        self.message_user(request, f'Approved {count} skill suggestion(s).')

    @admin.action(description='Reject suggestion')
    def reject_suggestion(self, request, queryset):
        from django.utils import timezone

        updated = queryset.filter(status=ArtisanCustomSkill.STATUS_PENDING).update(
            status=ArtisanCustomSkill.STATUS_REJECTED,
            reviewed_at=timezone.now(),
        )
        self.message_user(request, f'Rejected {updated} suggestion(s).')


@admin.register(ArtisanProfile)
class ArtisanProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'country', 'state', 'city', 'is_active', 'updated_at')
    list_filter = ('country', 'is_active')
    search_fields = ('user__username', 'city', 'state')
    filter_horizontal = ('skills',)

@admin.register(ArtisanWorkPhoto)
class ArtisanWorkPhotoAdmin(admin.ModelAdmin):
    list_display = ('artisan', 'order', 'created_at')

@admin.register(ArtisanWorkVideo)
class ArtisanWorkVideoAdmin(admin.ModelAdmin):
    list_display = ('artisan', 'order', 'video_url', 'created_at')

@admin.register(ClientRequest)
class ClientRequestAdmin(admin.ModelAdmin):
    list_display = ('client', 'skill', 'city', 'state', 'client_phone', 'status', 'created_at')
    list_filter = ('skill', 'status', 'state')

# Job Board Models
@admin.register(JobCategory)
class JobCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created_at')
    search_fields = ('name',)
    list_filter = ('created_at',)

@admin.register(JobListing)
class JobListingAdmin(admin.ModelAdmin):
    list_display = ('job_title', 'company_name', 'employer', 'job_type', 'location', 'is_active', 'is_closed', 'created_at')
    list_filter = ('job_type', 'is_active', 'is_closed', 'category', 'created_at')
    search_fields = ('job_title', 'company_name', 'employer__username', 'location', 'description')
    readonly_fields = ('created_at', 'updated_at', 'closed_at')
    date_hierarchy = 'created_at'

@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('job', 'applicant', 'status', 'created_at')
    list_filter = ('status', 'created_at', 'use_profile_as_resume')
    search_fields = ('job__job_title', 'applicant__username', 'cover_letter')
    readonly_fields = ('created_at', 'updated_at')

# Crowdfunding Models
@admin.register(CampaignCategory)
class CampaignCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created_at')
    search_fields = ('name',)
    list_filter = ('created_at',)

@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ('title', 'creator', 'category', 'target_amount', 'status', 'is_verified', 'created_at', 'end_date')
    list_filter = ('status', 'category', 'is_verified', 'is_flagged', 'created_at')
    search_fields = ('title', 'description', 'creator__username')
    readonly_fields = ('created_at', 'updated_at', 'approved_at', 'rejected_at', 'suspended_at')
    date_hierarchy = 'created_at'
    fieldsets = (
        ('Campaign Information', {
            'fields': ('title', 'description', 'category', 'creator', 'target_amount', 'currency', 'end_date')
        }),
        ('Status', {
            'fields': ('status', 'is_verified', 'is_flagged', 'fraud_score')
        }),
        ('Admin Actions', {
            'fields': ('approved_by', 'approved_at', 'admin_approval_notes', 'rejected_by', 'rejected_at', 'rejection_reason', 'suspended_by', 'suspended_at', 'suspension_reason')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )

admin.site.register(CampaignEvidence)
admin.site.register(Donation)
admin.site.register(CampaignEscrow)
admin.site.register(WithdrawalRequest)
admin.site.register(CampaignUpdate)
admin.site.register(CampaignUpdateImage)
admin.site.register(CampaignComment)
admin.site.register(CampaignReport)
admin.site.register(CampaignAdminAction)

def _soft_remove_reported_content(report):
    from network.models import Post, Reel, Product, Review, ServiceReview
    if report.post_id:
        Post.objects.filter(pk=report.post_id).update(moderation_removed=True)
    if report.reel_id:
        Reel.objects.filter(pk=report.reel_id).update(moderation_removed=True)
    if report.product_id:
        Product.objects.filter(pk=report.product_id).update(moderation_removed=True)
    if report.product_review_id:
        Review.objects.filter(pk=report.product_review_id).update(moderation_removed=True)
    if report.service_review_id:
        ServiceReview.objects.filter(pk=report.service_review_id).update(moderation_removed=True)


@admin.register(ContentReport)
class ContentReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'reporter', 'reported_user', 'category', 'status', 'created_at')
    list_filter = ('status', 'category', 'created_at')
    search_fields = ('reporter__username', 'reported_user__username', 'description')
    readonly_fields = ('created_at', 'updated_at', 'reporter', 'reported_user')
    fieldsets = (
        (None, {
            'fields': ('reporter', 'reported_user', 'category', 'description'),
        }),
        ('Resolution (shown to reporter in app + email)', {
            'fields': ('status', 'resolution_message', 'resolved_at'),
            'description': (
                'When you set a resolution message and move status away from “Pending review”, '
                'the reporter is notified (in-app + email) if this is the first resolution for this report.'
            ),
        }),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )

    actions = ['action_remove_content', 'action_no_violation', 'action_deactivate_author']

    def save_model(self, request, obj, form, change):
        prev = None
        if change:
            try:
                prev = ContentReport.objects.get(pk=obj.pk)
            except ContentReport.DoesNotExist:
                prev = None
        super().save_model(request, obj, form, change)
        if not change or prev is None:
            return
        # First time moving out of pending with a message (manual save on change form — bulk actions call notify themselves).
        became_resolved = (
            obj.status != 'pending'
            and (obj.resolution_message or '').strip()
            and (
                prev.status == 'pending'
                or not (prev.resolution_message or '').strip()
            )
        )
        if became_resolved:
            from network.api.moderation_views import notify_report_resolution

            notify_report_resolution(obj)

    @admin.action(description='Remove reported content + mark resolved (email reporter)')
    def action_remove_content(self, request, queryset):
        from django.utils import timezone
        from network.api.moderation_views import notify_report_resolution

        for r in queryset:
            _soft_remove_reported_content(r)
            r.status = 'removed'
            r.resolution_message = r.resolution_message or (
                'We reviewed your report and removed the content for violating our policies.'
            )
            r.resolved_at = timezone.now()
            r.save(update_fields=['status', 'resolution_message', 'resolved_at', 'updated_at'])
            notify_report_resolution(r)

    @admin.action(description='Mark no violation + notify reporter')
    def action_no_violation(self, request, queryset):
        from django.utils import timezone
        from network.api.moderation_views import notify_report_resolution

        for r in queryset:
            r.status = 'no_violation'
            r.resolution_message = r.resolution_message or (
                'We reviewed your report and did not find a policy violation.'
            )
            r.resolved_at = timezone.now()
            r.save(update_fields=['status', 'resolution_message', 'resolved_at', 'updated_at'])
            notify_report_resolution(r)

    @admin.action(description='Deactivate reported user account (eject)')
    def action_deactivate_author(self, request, queryset):
        from django.utils import timezone
        from network.api.moderation_views import notify_report_resolution

        for r in queryset:
            u = r.reported_user
            if u and u.is_superuser:
                continue
            if u:
                u.is_active = False
                u.save(update_fields=['is_active'])
            r.status = 'user_removed'
            r.resolution_message = r.resolution_message or (
                'We took action on the account you reported.'
            )
            r.resolved_at = timezone.now()
            r.save(update_fields=['status', 'resolution_message', 'resolved_at', 'updated_at'])
            notify_report_resolution(r)


@admin.register(UserBlock)
class UserBlockAdmin(admin.ModelAdmin):
    list_display = ('id', 'blocker', 'blocked', 'created_at')
    search_fields = ('blocker__username', 'blocked__username')


#AIFEEDBACK
@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ['id', 'prompt_preview', 'response_preview', 'user_feedback_preview', 'created_at']
    list_filter = ['created_at']
    search_fields = ['prompt', 'response', 'user_feedback']
    readonly_fields = ['created_at']
    
    def prompt_preview(self, obj):
        return obj.prompt[:50] + '...' if len(obj.prompt) > 50 else obj.prompt
    prompt_preview.short_description = 'Prompt'
    
    def response_preview(self, obj):
        return obj.response[:50] + '...' if len(obj.response) > 50 else obj.response
    response_preview.short_description = 'Response'
    
    def user_feedback_preview(self, obj):
        return obj.user_feedback[:50] + '...' if len(obj.user_feedback) > 50 else obj.user_feedback
    user_feedback_preview.short_description = 'Feedback'


class AuctionLotImageInline(admin.TabularInline):
    model = AuctionLotImage
    extra = 0


@admin.register(AuctionWeek)
class AuctionWeekAdmin(admin.ModelAdmin):
    list_display = ("auction_date", "bidding_open_at", "bidding_close_at")


@admin.register(AuctionLot)
class AuctionLotAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "seller", "status", "starting_bid", "current_bid", "state", "is_demo")
    list_filter = ("status", "category", "is_demo")
    search_fields = ("title", "seller__username", "city", "state")
    inlines = [AuctionLotImageInline]
    readonly_fields = ("current_bid", "bid_count", "high_bidder")


@admin.register(AuctionBid)
class AuctionBidAdmin(admin.ModelAdmin):
    list_display = ("id", "lot", "bidder", "amount", "created_at")
    search_fields = ("lot__title", "bidder__username")


@admin.register(AuctionWatch)
class AuctionWatchAdmin(admin.ModelAdmin):
    list_display = ("id", "lot", "user", "created_at")


@admin.register(AuctionModerationEvent)
class AuctionModerationEventAdmin(admin.ModelAdmin):
    list_display = ("id", "lot", "actor", "action", "created_at")
    readonly_fields = ("lot", "actor", "action", "note", "created_at")


@admin.register(AuctionSettlement)
class AuctionSettlementAdmin(admin.ModelAdmin):
    list_display = ("id", "lot", "buyer", "seller", "amount", "status", "payment_deadline", "offer_round")
    list_filter = ("status",)


@admin.register(AuctionBidderStatus)
class AuctionBidderStatusAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "unpaid_wins", "floor_locked", "sit_out_until", "locked_at")
    list_filter = ("floor_locked",)
    search_fields = ("user__username", "user__email")
    readonly_fields = ("locked_at", "updated_at")