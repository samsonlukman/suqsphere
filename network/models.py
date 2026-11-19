import secrets

from django.contrib.auth.models import AbstractUser
from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from django.utils import timezone

# --- Nigerian States Choices (moved before User model) ---
NIGERIAN_STATES = [
    ('ABIA', 'Abia'),
    ('ADAMAWA', 'Adamawa'),
    ('AKWA IBOM', 'Akwa Ibom'),
    ('ANAMBRA', 'Anambra'),
    ('BAUCHI', 'Bauchi'),
    ('BAYELSA', 'Bayelsa'),
    ('BENUE', 'Benue'),
    ('BORNO', 'Borno'),
    ('CROSS RIVER', 'Cross River'),
    ('DELTA', 'Delta'),
    ('EBONYI', 'Ebonyi'),
    ('EDO', 'Edo'),
    ('EKITI', 'Ekiti'),
    ('ENUGU', 'Enugu'),
    ('FCT', 'F.C.T. Abuja'),
    ('GOMBE', 'Gombe'),
    ('IMO', 'Imo'),
    ('JIGAWA', 'Jigawa'),
    ('KADUNA', 'Kaduna'),
    ('KANO', 'Kano'),
    ('KATSINA', 'Katsina'),
    ('KEBBI', 'Kebbi'),
    ('KOGI', 'Kogi'),
    ('KWARA', 'Kwara'),
    ('LAGOS', 'Lagos'),
    ('NASARAWA', 'Nasarawa'),
    ('NIGER', 'Niger'),
    ('OGUN', 'Ogun'),
    ('ONDO', 'Ondo'),
    ('OSUN', 'Osun'),
    ('OYO', 'Oyo'),
    ('PLATEAU', 'Plateau'),
    ('RIVERS', 'Rivers'),
    ('SOKOTO', 'Sokoto'),
    ('TARABA', 'Taraba'),
    ('YOBE', 'Yobe'),
    ('ZAMFARA', 'Zamfara'),
]

class User(AbstractUser):
    profile_pics = models.ImageField(upload_to='profile_pics/', null=True, blank=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    about = models.TextField(null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True, help_text="City where user is located")
    state = models.CharField(max_length=100, null=True, blank=True, help_text="State or region where user is located")
    country = models.CharField(max_length=100, default='Nigeria', help_text="Country where user is located")
    
    # Verification fields
    verified = models.BooleanField(default=False, help_text="Whether the user has been verified")
    verified_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp when user was verified")
    verification_level = models.CharField(
        max_length=20,
        choices=[
            ('basic', 'Basic Verification'),
            ('identity', 'Identity Verified'),
            ('business', 'Business Verified'),
            ('premium', 'Premium Verified'),
        ],
        null=True,
        blank=True,
        help_text="Level of verification (basic, identity, business, premium)"
    )

    # Embedly WaaS (wallet + virtual account). See network/embedly_service.py.
    embedly_customer_id = models.CharField(max_length=36, null=True, blank=True, db_index=True)
    embedly_wallet_id = models.CharField(max_length=36, null=True, blank=True)
    embedly_currency_id = models.CharField(max_length=36, null=True, blank=True)
    embedly_virtual_account_number = models.CharField(max_length=32, null=True, blank=True)
    embedly_virtual_bank_code = models.CharField(max_length=16, null=True, blank=True)
    embedly_virtual_bank_name = models.CharField(max_length=128, null=True, blank=True)
    embedly_wallet_provisioned_at = models.DateTimeField(null=True, blank=True)
    embedly_last_error = models.TextField(blank=True, default="")
    # Email/phone last sent to Embedly customer API (includes staging synthetic values).
    embedly_registered_email = models.CharField(max_length=120, null=True, blank=True)
    embedly_registered_phone = models.CharField(max_length=20, null=True, blank=True)
    # 1448 in-app wallet (Embedly) — user must accept terms before provisioning.
    embedly_wallet_terms_accepted_at = models.DateTimeField(null=True, blank=True)
    embedly_wallet_terms_version = models.CharField(max_length=32, blank=True, default="")
    # Last observed available wallet balance (for credit-change alerts).
    embedly_last_available_balance = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    embedly_last_credit_notified_at = models.DateTimeField(null=True, blank=True)


class AdminLoginChallenge(models.Model):
    """
    Short-lived email OTP for Django admin login (step 2 after password).
    Stored in DB so it works with multiple app workers (unlike default LocMem cache).
    """

    user = models.OneToOneField("User", on_delete=models.CASCADE, related_name="admin_login_challenge")
    code_hash = models.CharField(max_length=255)
    expires_at = models.DateTimeField(db_index=True)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Admin login challenge"
        verbose_name_plural = "Admin login challenges"

    def __str__(self):
        return f"AdminLoginChallenge(user_id={self.user_id})"

    @classmethod
    def issue_for_user(cls, user, *, digits: int, ttl_seconds: int):
        cls.objects.filter(user=user).delete()
        upper = 10**digits
        code = f"{secrets.randbelow(upper):0{digits}d}"
        now = timezone.now()
        obj = cls.objects.create(
            user=user,
            code_hash=make_password(code),
            expires_at=now + timezone.timedelta(seconds=ttl_seconds),
            last_sent_at=now,
        )
        return obj, code

    def is_expired(self):
        return timezone.now() >= self.expires_at

    def verify_code(self, raw_code: str) -> bool:
        if self.is_expired():
            return False
        return check_password(raw_code.strip(), self.code_hash)


class EmbedlyPayoutTransfer(models.Model):
    """Operator-initiated Embedly inter-bank payout (debit a user's VA → external bank)."""

    class Status(models.TextChoices):
        PENDING_INITIATE = "pending_initiate", "Pending initiate"
        SUBMITTED = "submitted", "Submitted"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"

    operator = models.ForeignKey(
        "User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="embedly_payout_transfers_operated",
    )
    target_user = models.ForeignKey(
        "User",
        on_delete=models.CASCADE,
        related_name="embedly_payout_transfers_as_wallet_holder",
    )
    amount_kobo = models.PositiveBigIntegerField()
    destination_bank_code = models.CharField(max_length=16)
    destination_bank_name = models.CharField(max_length=200, blank=True, default="")
    destination_account_number = models.CharField(max_length=20)
    destination_account_name = models.CharField(max_length=200)
    source_virtual_account_number = models.CharField(max_length=32)
    remarks = models.CharField(max_length=240, blank=True, default="")
    customer_transaction_reference = models.CharField(max_length=64, unique=True, db_index=True)
    embedly_transaction_reference = models.CharField(max_length=128, blank=True, db_index=True)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.PENDING_INITIATE,
    )
    raw_initiate_response = models.JSONField(default=dict, blank=True)
    raw_webhook_payload = models.JSONField(null=True, blank=True)
    webhook_received_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"EmbedlyPayout {self.customer_transaction_reference} ({self.status})"


class WalletHistoryEvent(models.Model):
    class Direction(models.TextChoices):
        CREDIT = "credit", "Credit"
        DEBIT = "debit", "Debit"

    user = models.ForeignKey(
        "User",
        on_delete=models.CASCADE,
        related_name="wallet_history_events",
    )
    direction = models.CharField(max_length=10, choices=Direction.choices, db_index=True)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.CharField(max_length=8, default="NGN")
    source = models.CharField(max_length=64, blank=True, default="")
    reference = models.CharField(max_length=128, blank=True, default="", db_index=True)
    note = models.CharField(max_length=255, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at", "-id")

    def __str__(self):
        return f"{self.user_id} {self.direction} {self.amount} {self.currency}"


class Post(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="post_user")
    postContent = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    pinned = models.BooleanField(default=False)
    moderation_removed = models.BooleanField(default=False, help_text="Hidden from feeds when True (admin moderation)")
    moderation_notes = models.TextField(blank=True)
    # Community automation: added to API reaction totals (see PostSerializer.get_total_reactions).
    reaction_display_boost = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-pinned', '-timestamp']
    

    def __str__(self):
        return f"{self.user} {self.postContent} {self.timestamp}"

class PostImage(models.Model):
    postContent = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="post_images")
    post_image = models.ImageField(upload_to='post_image/', null=True, blank=True)

    def __str__(self):
        return f"Image for {self.postContent}"


class Comment(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="userComment")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, blank=True, null=True, related_name="postComment")
    message = models.CharField(max_length=10000)
    timestamp = models.DateTimeField(auto_now_add=True)

    parent = models.ForeignKey(
        'self', # Refers to the Comment model itself
        on_delete=models.CASCADE,
        null=True,     # Parent is optional (top-level comments have no parent)
        blank=True,    # Allow null in forms/admin
        related_name='replies' # Use 'replies' to access child comments
    )

    class Meta:
        ordering = ['timestamp']
    

    def __str__(self):
        return f"{str(self.author)} wrote {self.message} on {self.post}"
    
class Follow(models.Model):
    following = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="following_user")
    follower = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="followed_user")

    def __str__(self):
        return f"{self.following} is following {self.follower}"


"""This is like a repitition of the Follow model above but I wanted to simplify
this for messages"""
class Friend(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers')
    
    class Meta:
        unique_together = ('follower', 'following')


class FriendRequest(models.Model):
    """Friend request model - when user sends friend request, they automatically follow the requested user"""
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_friend_requests')
    requested = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_friend_requests')
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('accepted', 'Accepted'),
            ('declined', 'Declined'),
        ],
        default='pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('requester', 'requested')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.requester.username} -> {self.requested.username} ({self.status})"

# This model represents a one-on-one chat
class Conversation(models.Model):
    participants = models.ManyToManyField(User, related_name='conversations')
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('accepted', 'Accepted'),
            ('rejected', 'Rejected'),
        ],
        default='accepted',
        help_text="Status of the conversation (pending for non-friend requests)"
    )
    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requested_conversations',
        help_text="User who initiated the conversation request"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
MESSAGE_REACTION_TYPES = (
    ("like", "Like"),
    ("love", "Love"),
    ("haha", "Haha"),
    ("sad", "Sad"),
    ("shock", "Shock"),
)


class Message(models.Model):
    ATTACH_NONE = ''
    ATTACH_IMAGE = 'image'
    ATTACH_VIDEO = 'video'
    ATTACH_AUDIO = 'audio'
    ATTACH_FILE = 'file'
    ATTACH_CHOICES = (
        (ATTACH_NONE, 'None'),
        (ATTACH_IMAGE, 'Image'),
        (ATTACH_VIDEO, 'Video'),
        (ATTACH_AUDIO, 'Audio'),
        (ATTACH_FILE, 'File'),
    )

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField(blank=True, default='')
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    reply_to = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replies',
    )
    edited_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    attachment = models.FileField(upload_to='chat/files/', null=True, blank=True)
    attachment_kind = models.CharField(max_length=10, choices=ATTACH_CHOICES, blank=True, default='')
    attachment_name = models.CharField(max_length=255, blank=True, default='')
    attachment_mime = models.CharField(max_length=120, blank=True, default='')
    story = models.ForeignKey(
        'Story',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chat_replies',
    )
    story_preview = models.ImageField(upload_to='chat/story_previews/', null=True, blank=True)
    story_caption = models.CharField(max_length=500, blank=True, default='')
    story_media_type = models.CharField(max_length=10, blank=True, default='')
    is_e2ee = models.BooleanField(default=False)
    ciphertext = models.TextField(blank=True, default='')
    e2ee_nonce = models.CharField(max_length=64, blank=True, default='')
    attachment_nonce = models.CharField(max_length=64, blank=True, default='')
    attachment_meta_cipher = models.TextField(blank=True, default='')

    def __str__(self):
        return f"{self.sender} | {self.conversation} | {self.timestamp}"

    @property
    def is_deleted(self):
        return self.deleted_at is not None


class UserE2EEKey(models.Model):
    """Device identity public key. The matching secret never leaves the phone."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='e2ee_key')
    public_key = models.CharField(max_length=88)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class ConversationE2EEWrap(models.Model):
    """Conversation key boxed to one participant. Server cannot unwrap it."""
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='e2ee_wraps')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='e2ee_wraps')
    from_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='e2ee_wraps_sent')
    wrapped_key = models.TextField()
    nonce = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('conversation', 'user')


class MessageReaction(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='reactions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_reactions')
    reaction_type = models.CharField(max_length=10, choices=MESSAGE_REACTION_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('message', 'user')
        indexes = [
            models.Index(fields=['message', 'reaction_type']),
        ]

    def __str__(self):
        return f"{self.user_id} {self.reaction_type} message {self.message_id}"


class GigChatMessage(models.Model):
    """Dedicated per-gig chat — separate from social Conversation/Message."""
    gig = models.ForeignKey('Gig', on_delete=models.CASCADE, related_name='chat_messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gig_chat_sent')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gig_chat_received')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['gig', 'created_at']),
        ]

    def __str__(self):
        return f"Gig#{self.gig_id} {self.sender_id}->{self.recipient_id}"

# Regular post reactions
class Like(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_like")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="post_like")

    def __str__(self):
        return f"{self.user} likes {self.post}"

class Sad(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="userSad")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="postSad")

    def __str__(self):
        return f"{self.user} reacts Sad on {self.post}"

class Love(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="userLove")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="postLove")

    def __str__(self):
        return f"{self.user} reacts Love on {self.post}"

class Haha(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="userHaha")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="postHaha")

    def __str__(self):
        return f"{self.user} reacts Haha on {self.post}"

class Shock(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="userShock")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="postShock")

    def __str__(self):
        return f"{self.user} reacts Shock on {self.post}"

class CommentLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_comment_likes")
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name="comment_likes")
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'comment') # A user can like a comment only once

    def __str__(self):
        return f"{self.user} likes comment {self.comment.id}"


# Reels Models
class Reel(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_reels")
    video = models.FileField(upload_to='reels/videos/')
    thumbnail = models.ImageField(upload_to='reels/thumbnails/', null=True, blank=True, help_text="Auto-generated from video for OG and grids")
    caption = models.TextField(blank=True, max_length=5000)
    timestamp = models.DateTimeField(auto_now_add=True)
    duration = models.FloatField(help_text="Video duration in seconds", null=True, blank=True)
    view_count = models.PositiveIntegerField(default=0)
    share_count = models.PositiveIntegerField(default=0)
    moderation_removed = models.BooleanField(default=False, help_text="Hidden from feeds when True (admin moderation)")
    moderation_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"Reel by {self.user.username} - {self.timestamp}"


class ReelLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_reel_likes")
    reel = models.ForeignKey(Reel, on_delete=models.CASCADE, related_name="reel_likes")
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'reel')  # A user can like a reel only once
    
    def __str__(self):
        return f"{self.user} likes reel {self.reel.id}"


class ReelView(models.Model):
    """Tracks that a user has viewed a reel. One view per user per reel counts toward view_count."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reel_views")
    reel = models.ForeignKey(Reel, on_delete=models.CASCADE, related_name="view_records")
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'reel')
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user} viewed reel {self.reel.id}"


STORY_REACTION_TYPES = (
    ("like", "Like"),
    ("love", "Love"),
    ("haha", "Haha"),
    ("sad", "Sad"),
    ("shock", "Shock"),
)


class Story(models.Model):
    """Ephemeral image/video that expires 24 hours after creation."""

    MEDIA_IMAGE = "image"
    MEDIA_VIDEO = "video"
    MEDIA_TYPE_CHOICES = (
        (MEDIA_IMAGE, "Image"),
        (MEDIA_VIDEO, "Video"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="stories")
    media = models.FileField(upload_to="stories/media/")
    thumbnail = models.ImageField(upload_to="stories/thumbnails/", null=True, blank=True)
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES, default=MEDIA_IMAGE)
    caption = models.CharField(max_length=500, blank=True, default="")
    duration = models.FloatField(null=True, blank=True, help_text="Video duration in seconds")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    view_count = models.PositiveIntegerField(default=0)
    moderation_removed = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["expires_at", "user"]),
            models.Index(fields=["user", "-created_at"]),
        ]

    def __str__(self):
        return f"Story {self.pk} by {self.user_id}"

    def is_active(self, now=None):
        now = now or timezone.now()
        return (
            not self.moderation_removed
            and self.created_at <= now < self.expires_at
        )


class StoryReaction(models.Model):
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="story_reactions")
    reaction_type = models.CharField(max_length=10, choices=STORY_REACTION_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("story", "user")
        indexes = [
            models.Index(fields=["story", "reaction_type"]),
        ]

    def __str__(self):
        return f"{self.user_id} {self.reaction_type} story {self.story_id}"


class StoryView(models.Model):
    """One view record per user per story (used for unviewed rings)."""

    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name="view_records")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="story_views")
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("story", "user")
        ordering = ["-viewed_at"]

    def __str__(self):
        return f"{self.user_id} viewed story {self.story_id}"


class ReelComment(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_reel_comments")
    reel = models.ForeignKey(Reel, on_delete=models.CASCADE, related_name="reel_comments")
    message = models.CharField(max_length=10000)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies'
    )
    
    class Meta:
        ordering = ['timestamp']
    
    def __str__(self):
        return f"{self.author} commented on reel {self.reel.id}"
    
class GroupCategory(models.Model):
    """Topic labels for community groups (search & discovery)."""
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


# Define the Group model and GroupPost model
class Group(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_groups')
    members = models.ManyToManyField(User, related_name='group_members', blank=True)
    image = models.ImageField(upload_to='group_images/', null=True, blank=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    category = models.ForeignKey(
        GroupCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='groups',
    )
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.name}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.slug:
            from django.utils.text import slugify
            base = (slugify(self.name)[:80] or 'group')
            self.slug = f"{base}-{self.pk}"[:120]
            super().save(update_fields=['slug'])





class SharePost(models.Model):
    sharer = models.ForeignKey(User, on_delete=models.CASCADE, null=True, related_name='shared_posts')
    shared_post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, default=None)
    shared_to = models.ForeignKey(User, on_delete=models.CASCADE, null=True, default=None)
    timestamp = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.sharer} shared {self.shared_post} to {self.shared_to}"


class GroupShare(models.Model):
    sharer = models.ForeignKey(User, on_delete=models.CASCADE, null=True, related_name='group_share')
    shared_post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, default=None)
    shared_to = models.ForeignKey(Group, on_delete=models.CASCADE, null=True, default=None)
    timestamp = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.sharer} shared {self.shared_post} to {self.shared_to}"
    
#Group post reactions
class GroupPost(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="group_posts")
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="group_post_user")
    postContent = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    groupshare = models.ForeignKey(GroupShare, on_delete=models.CASCADE, null=True, blank=True)

    def __str__(self):
        return f"{self.postContent} by {self.user}"
           
class GroupPostImage(models.Model):
    postContent = models.ForeignKey(GroupPost, on_delete=models.CASCADE, related_name="group_post_images")
    post_image = models.ImageField(upload_to='post_image/', null=True, blank=True)

    def __str__(self):
        return f"Image for {self.postContent}"
    
class GroupComment(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="group_userComment")
    post = models.ForeignKey(GroupPost, on_delete=models.CASCADE, blank=True, null=True, related_name="group_postComment")
    message = models.CharField(max_length=10000)
    timestamp = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{str(self.author)} commented on {self.post}"
    


class GroupLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="group_user_like")
    post = models.ForeignKey(GroupPost, on_delete=models.CASCADE, related_name="group_post_like")

    def __str__(self):
        return f"{self.user} likes {self.post}"

class GroupSad(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="group_userSad")
    post = models.ForeignKey(GroupPost, on_delete=models.CASCADE, related_name="group_postSad")

    def __str__(self):
        return f"{self.user} reacts Sad on {self.post}"

class GroupLove(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="group_userLove")
    post = models.ForeignKey(GroupPost, on_delete=models.CASCADE, related_name="group_postLove")

    def __str__(self):
        return f"{self.user} reacts Love on {self.post}"

class GroupHaha(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="group_userHaha")
    post = models.ForeignKey(GroupPost, on_delete=models.CASCADE, related_name="group_postHaha")

    def __str__(self):
        return f"{self.user} reacts Haha on {self.post}"

class GroupShock(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="group_userShock")
    post = models.ForeignKey(GroupPost, on_delete=models.CASCADE, related_name="group_postShock")

    def __str__(self):
        return f"{self.user} reacts Shock on {self.post}"
    

class LibraryCategory(models.Model):
    CATEGORY_CHOICES = [
        ('Science', 'Science'),
        ('IT', 'IT'),
        ('Math', 'Math'),
        ('Skills and Self-growth', 'Skills and Self-growth'),
        ('Agriculture', 'Agriculture'),
        ('Finance', 'Finance'),
        ('Economics', 'Economics'),
        ('Philosophy', 'Philosophy'),
        ('Others', 'Others'),
    ]

    categoryName = models.CharField(max_length=50, choices=CATEGORY_CHOICES)

    def __str__(self):
        return self.categoryName

class LibraryImage(models.Model):
    content = models.ForeignKey(LibraryCategory, on_delete=models.CASCADE, related_name='libraryimage_set')
    post_image = models.ImageField(upload_to='post_image/', null=True, blank=True)

    def __str__(self):
        return f"Image for {self.content}"

class LibraryDocument(models.Model):
    title = models.CharField(max_length=100)
    category = models.ForeignKey(LibraryCategory, on_delete=models.CASCADE, blank=True, null=True)
    file = models.FileField(upload_to='library/documents/')
    views = models.PositiveIntegerField(default=0)
    viewers_ip = models.TextField(blank=True)
    upload_date = models.DateTimeField(auto_now_add=True)
    uploader = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.title

class Video(models.Model):
    title = models.CharField(max_length=100)
    category = models.ForeignKey(LibraryCategory, on_delete=models.CASCADE, blank=True, null=True)
    file = models.FileField(upload_to='library/videos/')
    views = models.PositiveIntegerField(default=0)
    viewers_ip = models.TextField(blank=True)
    upload_date = models.DateTimeField(auto_now_add=True)
    uploader = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.title

    
class FavoriteDocument(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    document = models.ForeignKey('LibraryDocument', on_delete=models.CASCADE)

class FavoriteVideo(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    video = models.ForeignKey('Video', on_delete=models.CASCADE)



class ForumTopic(models.Model):
    title = models.CharField(max_length=200)
    creator = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class ForumTopicImage(models.Model):
    content = models.ForeignKey(ForumTopic, on_delete=models.CASCADE, related_name="forum_topic_post_images")
    post_image = models.ImageField(upload_to='post_image/', null=True, blank=True)

    def __str__(self):
        return f"Image for {self.content}"

class ForumPost(models.Model):
    content = models.TextField()
    topic = models.ForeignKey(ForumTopic, on_delete=models.CASCADE, related_name='posts')
    creator = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Post by {self.creator.username} in {self.topic.title}"

class Announcement(models.Model):
    poster = models.ForeignKey(User, on_delete=models.CASCADE, related_name="announcement_poster")
    title = models.CharField(max_length=100)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} announced by {self.poster}"
    
class AnnouncementPostImage(models.Model):
    content = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name="announcement_post_images")
    post_image = models.ImageField(upload_to='post_image/', null=True, blank=True)

    def __str__(self):
        return f"Image for {self.content}"


class Category(models.Model):
    categoryName = models.CharField(max_length=50)

    def __str__(self):
        return self.categoryName


class Currency(models.Model):
    currencyName = models.CharField(max_length=50, default="NGN")

    def __str__(self):
        return self.currencyName


class Bid(models.Model):
    bid = models.FloatField(default=0)
    user = models.ForeignKey('User', on_delete=models.CASCADE, blank=True, null=True, related_name="Userbid")


class Listing(models.Model):
    title = models.CharField(max_length=100)
    transaction_reference = models.CharField(max_length=100, default="aa")
    description = models.CharField(max_length=1000)
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE, blank=True, null=True, related_name="currency")
    price = models.ForeignKey(Bid, on_delete=models.CASCADE, blank=True, null=True, related_name="bidPrice")
    isActive = models.BooleanField(default=True)
    completed = models.BooleanField(default=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="user")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, blank=True, null=True, related_name="category")

    def __str__(self):
        return f"{self.title}, {self.currency}{self.price}"
    


class ListingImage(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to='images/')

    def __str__(self):
        return f"Image for {self.listing.title}"


class auctions_Comment(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True, related_name="auctions_userComment")
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, blank=True, null=True, related_name="listingComment")
    message = models.CharField(max_length=500)

    def __str__(self):
        return f"{self.author} commented on {self.listing}"


# Database for Market 

class Water(models.Model):
    table = models.IntegerField()



class Product(models.Model):
    # Basic Product Details
    title = models.CharField(max_length=100)
    description = models.TextField(max_length=1000)
    
    # --- PRODUCT ADDRESS FIELDS FOR TERMINAL AFRICA ---
    country = models.CharField(max_length=100, default='Nigeria', help_text="Country where product is located")
    state = models.CharField(
        max_length=50,
        choices=NIGERIAN_STATES,
        default='LAGOS',  
        help_text="State where product is located"
    )
    city = models.CharField(max_length=100, default='Ikeja', help_text="City where product is located")
    address_line1 = models.CharField(max_length=255, default='1, Denro Estate', help_text="Primary address line")
    address_line2 = models.CharField(max_length=255, blank=True, null=True, help_text="Secondary address line (optional)")
    postal_code = models.CharField(max_length=20, blank=True, null=True, help_text="Postal/ZIP code")
    
    # Financials and Inventory
    price = models.DecimalField(max_digits=20, decimal_places=2)
    currency = models.ForeignKey('Currency', on_delete=models.SET_NULL, null=True, related_name="products")
    stock_quantity = models.PositiveIntegerField(default=1)
    weight = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, default=2)
    
    # Status and Metadata
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_sold_out = models.BooleanField(default=False)
    poor = models.BooleanField(default=False, help_text='Mark product as poor to push it to the end of listings')
    moderation_removed = models.BooleanField(default=False, help_text="Hidden from marketplace when True (admin moderation)")
    moderation_notes = models.TextField(blank=True)
    
    # Product Rating (average of all reviews)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_reviews = models.PositiveIntegerField(default=0)
    
    # Relationships
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name="listed_products")
    category = models.ForeignKey('Category', on_delete=models.SET_NULL, null=True, related_name="products")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.title} by {self.seller.username} ({self.get_state_display()})"

    def save(self, *args, **kwargs):
        # Automatically update is_sold_out based on stock
        # NOTE: Keeping the is_sold_out logic as requested by user in the history.
        self.is_sold_out = (self.stock_quantity == 0)
        super().save(*args, **kwargs)

    def update_rating_stats(self):
        """Update average rating and total reviews from all reviews"""
        from django.db.models import Avg, Count
        reviews = self.reviews.all()
        stats = reviews.aggregate(
            avg_rating=Avg('rating'),
            total=Count('id')
        )
        self.average_rating = stats['avg_rating'] or 0.00
        self.total_reviews = stats['total'] or 0
        self.save(update_fields=['average_rating', 'total_reviews'])

# Order Statuses
STATUS_CHOICES = [
    ('Pending', 'Pending'),
    ('Processing', 'Processing'),
    ('Paid', 'Paid'),
    ('Shipped', 'Shipped'),
    ('Delivered', 'Delivered'),
    ('Cancelled', 'Cancelled'),
]


class ManualDelivery(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='manual_deliveries')
    order = models.OneToOneField('Order', on_delete=models.CASCADE, related_name='manual_delivery', null=True, blank=True)
    full_name = models.CharField(max_length=255)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)
    total_items = models.PositiveIntegerField(default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Update In Orders')

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Auto-update order status to match manual delivery status
        if self.order and self.status != self.order.status:
            self.order.status = self.status
            self.order.save(update_fields=['status'])

    def __str__(self):
        return f"Order by {self.user.username} on {self.created_at}: {self.reference}"

class Order(models.Model):
    buyer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="orders")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    order_currency = models.ForeignKey('Currency', on_delete=models.SET_NULL, null=True, related_name="orders", default=18)

    # Origin state for this order (product group); one checkout batch may create multiple orders
    state = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text='State/region where items in this order ship from (matches product.state group)',
    )

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    delivery_type = models.CharField(max_length=50, default='manual')  # e.g., Standard, Express

    # Payment / Transaction details
    transaction_id = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text='Flutterwave transaction id (may be shared across orders from one payment)',
    )
    flutterwave_tx_ref = models.CharField(max_length=255, blank=True, null=True)
    payment_status = models.CharField(
        max_length=20,
        choices=[
            ('Pending', 'Pending'),
            ('Successful', 'Successful'),
            ('Failed', 'Failed'),
        ],
        default='Pending',
    )

    # --- Terminal Africa automated shipping metadata ---
    terminal_africa_pickup_address_id = models.CharField(max_length=255, blank=True, null=True)
    terminal_africa_delivery_address_id = models.CharField(max_length=255, blank=True, null=True)
    terminal_africa_parcel_id = models.CharField(max_length=255, blank=True, null=True)
    terminal_africa_shipment_id = models.CharField(max_length=255, blank=True, null=True)
    terminal_africa_rate_id = models.CharField(max_length=255, blank=True, null=True)
    terminal_africa_carrier_name = models.CharField(max_length=255, blank=True, null=True)
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    # Store delivery address provided at checkout (JSON string for maximum DB compatibility)
    delivery_address_json = models.TextField(blank=True, null=True)
    delivery_status = models.CharField(
        max_length=20,
        choices=[
            ('Pending', 'Pending'),
            ('PickedUp', 'Picked Up'),
            ('InTransit', 'In Transit'),
            ('Delivered', 'Delivered'),
        ],
        default='Pending',
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.id} by {self.buyer.username if self.buyer else 'Unknown'}: {self.buyer.phone_number}, {self.buyer.email}"


class OrderItem(models.Model):
    order = models.ForeignKey('Order', on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey('Product', on_delete=models.SET_NULL, null=True, related_name="ordered_items")
    seller = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="order_sales")  # 🧩 NEW FIELD
    quantity = models.PositiveIntegerField(default=1)
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)  # locked price
    shirt_size = models.CharField(max_length=4, blank=True, default="")
    shirt_color = models.CharField(max_length=16, blank=True, default="")

    def subtotal(self):
        return self.quantity * self.price_at_purchase

    def __str__(self):
        return f"{self.quantity} x {self.product.title if self.product else 'Deleted Product'}"


class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cart")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for {self.user.username}"


class CartItem(models.Model):
    cart = models.ForeignKey('Cart', on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey('Product', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    shirt_size = models.CharField(max_length=4, blank=True, default="")
    shirt_color = models.CharField(max_length=16, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product", "shirt_size", "shirt_color"],
                name="network_cartitem_cart_product_shirt_variant_uniq",
            ),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.product.title} in cart"

class CompletedPurchase(models.Model):
    buyer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="purchases")
    seller = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="completed_sales")
    product = models.ForeignKey('Product', on_delete=models.SET_NULL, null=True, related_name="completed_purchases")
    quantity = models.PositiveIntegerField(default=1)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    
    PAYMENT_METHODS = [
        ('wallet', 'Wallet'),
        ('card', 'Card'),
        ('ussd', 'USSD'),
        ('bank_transfer', 'Bank Transfer'),
    ]
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='wallet')

    STATUS_CHOICES = [
        ('Completed', 'Completed'),
        ('Refunded', 'Refunded'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Completed')

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.title} - {self.buyer.username} → {self.seller.username}"

    
class MarketComment(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="market_comments", default=1)
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name="comments")
    message = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.author.username} commented on {self.product.title}"
    
class MarketImage(models.Model):
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to='product_images/') # More descriptive upload path
    
    def __str__(self):
        return f"Image for {self.product.title}"

# models.py
class Review(models.Model):
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='reviews')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='product_reviews')
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.TextField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    moderation_removed = models.BooleanField(default=False, help_text="Hidden when True (admin moderation)")
    moderation_notes = models.TextField(blank=True)

    class Meta:
        unique_together = ('product', 'author')  # A user can only review a product once

    def __str__(self):
        return f"Review by {self.author.username} for {self.product.title}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update product's average rating and total reviews
        self.product.update_rating_stats()

    def delete(self, *args, **kwargs):
        product = self.product
        super().delete(*args, **kwargs)
        # Update product's average rating after deletion
        product.update_rating_stats()

    def delete(self, *args, **kwargs):
        product = self.product
        super().delete(*args, **kwargs)
        # Update product's average rating after deletion
        product.update_rating_stats()

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update product's average rating and total reviews
        self.update_product_rating()

    def delete(self, *args, **kwargs):
        product = self.product
        super().delete(*args, **kwargs)
        # Update product's average rating after deletion
        product.update_rating_stats()

    def update_product_rating(self):
        """Update the product's average rating and total reviews count"""
        from django.db.models import Avg, Count
        reviews = Review.objects.filter(product=self.product)
        stats = reviews.aggregate(
            avg_rating=Avg('rating'),
            total=Count('id')
        )
        self.product.average_rating = stats['avg_rating'] or 0.00
        self.product.total_reviews = stats['total'] or 0
        self.product.save(update_fields=['average_rating', 'total_reviews'])


class DeviceToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='device_tokens')
    token = models.CharField(max_length=255, unique=True)  # One token per device
    device_name = models.CharField(max_length=100, blank=True, null=True)  # Optional
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.token[:20]}"


class IslamicQuote(models.Model):
    """Pool of Islamic life/business quotes; each row is consumed once then deleted."""

    CATEGORY_LIFE = "life"
    CATEGORY_BUSINESS = "business"
    CATEGORY_CHOICES = [
        (CATEGORY_LIFE, "Life"),
        (CATEGORY_BUSINESS, "Business"),
    ]

    text = models.TextField()
    source = models.CharField(max_length=255, blank=True, default="")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=CATEGORY_LIFE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        indexes = [
            models.Index(fields=["category", "id"]),
        ]

    def __str__(self):
        return f"{self.category}: {self.text[:60]}…"


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('follow', 'Follow'),
        ('reaction', 'Reaction'),
        ('comment', 'Comment'),
        ('purchase', 'Purchase'),
        ('message', 'Message'),
        ('msg_request_accepted', 'Message Request Accepted'),
        ('post', 'Post'),
        ('system', 'System'),
        ('ai_daily', 'AI Daily'),
        ('daily_market_update', 'Daily Market Update'),
        ('gig_application', 'Gig Application'),
        ('gig_accepted', 'Gig Accepted'),
        ('gig_completed', 'Gig Completed'),
        ('job_application', 'Job Application'),
        ('escrow_held', 'Escrow Held'),
        ('escrow_released', 'Escrow Released'),
        ('campaign_approved', 'Campaign Approved'),
        ('campaign_rejected', 'Campaign Rejected'),
        ('campaign_suspended', 'Campaign Suspended'),
        ('campaign_donation', 'Campaign Donation'),
        ('campaign_update', 'Campaign Update'),
        ('campaign_comment', 'Campaign Comment'),
        ('withdrawal_approved', 'Withdrawal Approved'),
        ('withdrawal_rejected', 'Withdrawal Rejected'),
        ('new_product', 'New Product'),
        ('market_promo', 'Market Promo'),
        ('reply', 'Reply'),
        ('tag', 'Tag'),
        ('mention', 'Mention'),
        ('like', 'Like'),
        ('friend_request', 'Friend Request'),
        ('friend_request_accepted', 'Friend Request Accepted'),
        ('message_request', 'Message Request'),
        ('artisan_request', 'Artisan Request'),
        ('artisan_application', 'Artisan Application'),
        ('auction_outbid', 'Auction Outbid'),
        ('auction_won', 'Auction Won'),
        ('auction_opening', 'Auction Opening'),
        ('auction_info', 'Auction Information'),
    ]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='sent_notifications')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    message = models.TextField()
    url = models.CharField(max_length=255, blank=True, null=True)  # Optional link to open on click
    metadata = models.JSONField(default=dict, blank=True)  # can store {"post_id": 12} or {"order_id": 3}
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.notification_type} -> {self.recipient}"


#KnowislamAI
class Feedback(models.Model):
    prompt = models.TextField()
    response = models.TextField()
    user_feedback = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Feedback {self.id} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class PostTag(models.Model):
    """Model to track users tagged in posts"""
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='tagged_users')
    tagged_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tags_in_posts')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('post', 'tagged_user')

    def __str__(self):
        return f"{self.post.id} - {self.tagged_user.username}"


class CommentTag(models.Model):
    """Model to track users tagged/mentioned in comments"""
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name='tagged_users')
    tagged_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tags_in_comments')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('comment', 'tagged_user')

    def __str__(self):
        return f"{self.comment.id} - {self.tagged_user.username}"


# ============================================================================
# SERVICES MARKETPLACE (Upwork-like) MODELS
# ============================================================================

class ServiceCategory(models.Model):
    """Categories for services/gigs (e.g., Web Development, Design, Writing)"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Icon class name or emoji")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Service Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Gig(models.Model):
    """Service marketplace listing: hire (client needs work) or offer (provider advertises a service)."""
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('completed_pending_admin', 'Completed - Pending Admin'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    LISTING_TYPE_CHOICES = [
        ('hire', 'Hire — someone needs work done'),
        ('offer', 'Offer — provider advertises a service'),
    ]

    listing_type = models.CharField(
        max_length=10,
        choices=LISTING_TYPE_CHOICES,
        default='hire',
        db_index=True,
        help_text="hire = job/request; offer = service provider listing (browse under People).",
    )

    # Basic Information
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(ServiceCategory, on_delete=models.SET_NULL, null=True, related_name='gigs')
    required_skills = models.CharField(max_length=500, help_text="Comma-separated list of required skills")
    
    # Client Information
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posted_gigs')
    
    # Budget and Timeline
    budget = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.ForeignKey('Currency', on_delete=models.SET_NULL, null=True, related_name='gigs')
    deadline = models.DateTimeField()
    
    # Status and Metadata
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='open')
    
    # Completion tracking (for admin)
    is_completed = models.BooleanField(
        default=False,
        help_text="Marked as completed by admin when paying out. Used to track completed jobs count."
    )
    completed_at = models.DateTimeField(null=True, blank=True, help_text="When admin marked this as completed")
    
    # Selected Freelancer (when client accepts an application)
    selected_freelancer = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='accepted_gigs'
    )
    selected_application = models.ForeignKey(
        'GigApplication', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='accepted_for_gig'
    )
    
    # Escrow Information
    escrow_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    escrow_transaction_ref = models.CharField(max_length=255, blank=True, null=True)
    escrow_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('held', 'Held'),
            ('released', 'Released'),
            ('refunded', 'Refunded'),
        ],
        default='pending',
    )
    # Payment/Funding tracking
    is_funded = models.BooleanField(default=False, help_text="Whether the gig has been funded by the client")
    funded_at = models.DateTimeField(null=True, blank=True, help_text="When the gig was funded")
    flutterwave_payment_ref = models.CharField(max_length=255, blank=True, null=True, unique=True, help_text="Flutterwave transaction reference for funding payment")
    flutterwave_transaction_id = models.CharField(max_length=255, blank=True, null=True, help_text="Flutterwave transaction ID")
    funded_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, help_text="Amount that was funded")

    # Direct artisan booking (handy-pros style)
    is_direct_booking = models.BooleanField(
        default=False,
        help_text='True when client booked a specific expert directly',
    )
    is_open_job = models.BooleanField(
        default=False,
        help_text='True when client posted a job open to multiple expert proposals',
    )
    artisan_skill = models.ForeignKey(
        'ArtisanSkill',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gigs',
    )
    location_state = models.CharField(max_length=100, blank=True)
    location_city = models.CharField(max_length=100, blank=True)
    location_area = models.CharField(max_length=100, blank=True)
    location_address = models.CharField(max_length=255, blank=True)
    scheduled_date = models.DateField(null=True, blank=True)
    scheduled_time = models.TimeField(null=True, blank=True)
    accepted_quote = models.ForeignKey(
        'ArtisanQuote',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='accepted_for_gigs',
    )
    agreed_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Locked price when client accepts an expert quote',
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['client', '-created_at']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['listing_type', 'status', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} by {self.client.username} - {self.get_status_display()}"


class ArtisanQuote(models.Model):
    """Expert price quote for a direct artisan booking."""
    QUOTE_TYPE_CHOICES = [
        ('job', 'Job Quote'),
        ('inspection', 'Inspection / Call-out Fee'),
        ('change_order', 'Change Order'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
        ('superseded', 'Superseded'),
    ]

    gig = models.ForeignKey(Gig, on_delete=models.CASCADE, related_name='artisan_quotes')
    expert = models.ForeignKey(User, on_delete=models.CASCADE, related_name='artisan_quotes_sent')
    quote_type = models.CharField(max_length=20, choices=QUOTE_TYPE_CHOICES, default='job')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    parent_quote = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='change_orders',
    )
    expires_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Quote ₦{self.amount} for {self.gig.title} ({self.status})"


class ArtisanQuoteMilestone(models.Model):
    """A priced milestone within an expert quote."""
    STATUS_CHOICES = [
        ('pending', 'Pending funding'),
        ('funded', 'Funded in escrow'),
        ('in_progress', 'In progress'),
        ('completed_pending_payout', 'Complete — pending admin payout'),
        ('paid_out', 'Paid out to expert'),
        ('cancelled', 'Cancelled'),
    ]

    quote = models.ForeignKey(ArtisanQuote, on_delete=models.CASCADE, related_name='milestones')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    sort_order = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='pending')
    completed_at = models.DateTimeField(null=True, blank=True)
    funded_at = models.DateTimeField(null=True, blank=True)
    paid_out_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f"{self.title} — ₦{self.amount} ({self.status})"


class ArtisanMilestoneEscrow(models.Model):
    """Escrow hold for a single milestone payment."""
    STATUS_CHOICES = [
        ('held', 'Funds Held'),
        ('released_to_freelancer', 'Released to Expert'),
        ('refunded_to_client', 'Refunded to Client'),
        ('failed', 'Payment Failed'),
    ]

    milestone = models.OneToOneField(
        ArtisanQuoteMilestone, on_delete=models.CASCADE, related_name='escrow_payment'
    )
    gig = models.ForeignKey(Gig, on_delete=models.CASCADE, related_name='milestone_escrows')
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='milestone_escrows_as_client')
    expert = models.ForeignKey(User, on_delete=models.CASCADE, related_name='milestone_escrows_as_expert')
    quote_amount = models.DecimalField(max_digits=12, decimal_places=2)
    platform_fee = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=12, decimal_places=2, help_text='Total charged to client')
    flutterwave_tx_ref = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='held')
    released_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Milestone escrow {self.milestone_id} — {self.get_status_display()}"


class GigDispute(models.Model):
    """Escrow mediation/dispute tickets for gigs"""
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('under_review', 'Under Review'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    ]
    
    gig = models.ForeignKey(Gig, on_delete=models.CASCADE, related_name='disputes')
    complainant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gig_disputes_filed')
    complainant_role = models.CharField(
        max_length=20,
        choices=[
            ('client', 'Client (Gig Poster)'),
            ('freelancer', 'Freelancer'),
        ],
        help_text="Role of the person filing the dispute"
    )
    complaint_message = models.TextField(help_text="Details of the complaint/dispute")
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    admin_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_gig_disputes',
        limit_choices_to={'is_staff': True}
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['gig', '-created_at']),
            models.Index(fields=['complainant', '-created_at']),
        ]
    
    def __str__(self):
        return f"Dispute by {self.complainant.username} on Gig #{self.gig.id} - {self.get_status_display()}"


class GigApplication(models.Model):
    """Application submitted by freelancers for gigs"""
    gig = models.ForeignKey(Gig, on_delete=models.CASCADE, related_name='applications')
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gig_applications')
    
    # Proposal Details
    proposal_message = models.TextField()
    proposed_price = models.DecimalField(max_digits=12, decimal_places=2)
    estimated_delivery_time = models.CharField(
        max_length=50, 
        help_text="e.g., '2 weeks', '1 month', '3 days'"
    )
    
    # Status
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # CV/Resume upload (optional)
    cv = models.FileField(
        upload_to='gig_cvs/',
        null=True,
        blank=True,
        help_text="CV/Resume file (PDF, DOC, DOCX)"
    )
    
    # Completion tracking (for admin)
    is_completed = models.BooleanField(
        default=False,
        help_text="Marked as completed by admin when paying out. Used to track completed jobs count."
    )
    completed_at = models.DateTimeField(null=True, blank=True, help_text="When admin marked this as completed")
    
    # Policy Acceptance
    policy_accepted = models.BooleanField(default=False)
    policy_accepted_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('gig', 'freelancer')  # One application per freelancer per gig
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.freelancer.username} applied for {self.gig.title}"


# ============================================================================
# JOB BOARD (Indeed-like) MODELS
# ============================================================================

class JobCategory(models.Model):
    """Categories for job listings"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Job Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class JobListing(models.Model):
    """Job posting by employers"""
    JOB_TYPE_CHOICES = [
        ('full_time', 'Full Time'),
        ('part_time', 'Part Time'),
        ('contract', 'Contract'),
        ('internship', 'Internship'),
        ('remote', 'Remote'),
    ]
    
    # Basic Information
    job_title = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200)
    job_type = models.CharField(max_length=20, choices=JOB_TYPE_CHOICES)
    location = models.CharField(max_length=200, help_text="City, State or 'Remote'")
    category = models.ForeignKey(JobCategory, on_delete=models.SET_NULL, null=True, related_name='jobs')
    
    # Job Details
    description = models.TextField()
    requirements = models.TextField(help_text="Required skills, experience, etc.")
    
    # Compensation
    salary_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_currency = models.ForeignKey('Currency', on_delete=models.SET_NULL, null=True, related_name='job_listings')
    salary_type = models.CharField(
        max_length=20,
        choices=[
            ('hourly', 'Per Hour'),
            ('daily', 'Per Day'),
            ('weekly', 'Per Week'),
            ('monthly', 'Per Month'),
            ('yearly', 'Per Year'),
        ],
        default='monthly',
    )
    
    # Employer Information (poster)
    employer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_listings')
    
    # Worker (user assigned the job)
    worker = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_jobs',
        help_text="User assigned to work on this job"
    )
    
    # Status
    is_active = models.BooleanField(default=True)
    is_closed = models.BooleanField(default=False)
    closed_at = models.DateTimeField(null=True, blank=True)
    
    # Completion tracking (for admin)
    is_completed = models.BooleanField(
        default=False,
        help_text="Marked as completed by admin when paying out. Used to track completed jobs count."
    )
    completed_at = models.DateTimeField(null=True, blank=True, help_text="When admin marked this as completed")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_closed', '-created_at']),
            models.Index(fields=['employer', '-created_at']),
            models.Index(fields=['category', 'job_type']),
        ]
    
    def __str__(self):
        return f"{self.job_title} at {self.company_name}"


class JobApplication(models.Model):
    """Application submitted by users for jobs"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewing', 'Reviewing'),
        ('shortlisted', 'Shortlisted'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]
    
    job = models.ForeignKey(JobListing, on_delete=models.CASCADE, related_name='applications')
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_applications')
    
    # Application Details
    cover_letter = models.TextField()
    resume = models.FileField(upload_to='job_resumes/', null=True, blank=True)
    use_profile_as_resume = models.BooleanField(
        default=False, 
        help_text="Use user profile information as resume"
    )
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Completion tracking (for admin)
    is_completed = models.BooleanField(
        default=False,
        help_text="Marked as completed by admin when paying out. Used to track completed jobs count."
    )
    completed_at = models.DateTimeField(null=True, blank=True, help_text="When admin marked this as completed")
    
    # Policy Acceptance
    policy_accepted = models.BooleanField(default=False)
    policy_accepted_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('job', 'applicant')  # One application per user per job
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.applicant.username} applied for {self.job.job_title}"


# ============================================================================
# ARTISANS (Local trades: carpenter, mechanic, driver, etc.)
# ============================================================================

class ArtisanSkill(models.Model):
    """Skill categories for artisans (carpenter, mechanic, plumber, etc.)"""
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class ArtisanCustomSkill(models.Model):
    """
    Extra trade labels on an artisan profile. Used for search/discovery only until approved.
    Official matching still uses ArtisanSkill M2M on ArtisanProfile.
    """
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending review'),
        (STATUS_APPROVED, 'Approved (promoted to official list)'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    profile = models.ForeignKey(
        'ArtisanProfile',
        on_delete=models.CASCADE,
        related_name='custom_skills',
    )
    name = models.CharField(max_length=80)
    normalized_name = models.CharField(max_length=80, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'normalized_name'],
                name='uniq_artisan_custom_skill_per_profile',
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


class ArtisanProfile(models.Model):
    """Profile for users who are artisans (location, skills, portfolio)"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='artisan_profile')
    country = models.CharField(max_length=100, default='Nigeria')
    state = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    skills_description = models.TextField(blank=True, help_text="Description of skills and experience")
    skills = models.ManyToManyField(ArtisanSkill, related_name='artisans', blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"Artisan profile: {self.user.username}"


class ArtisanWorkPhoto(models.Model):
    """Portfolio photo for artisan (max 10 per profile)"""
    artisan = models.ForeignKey(ArtisanProfile, on_delete=models.CASCADE, related_name='work_photos')
    image = models.ImageField(upload_to='artisan_work_photos/')
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"Photo {self.order} for {self.artisan.user.username}"


class ArtisanWorkVideo(models.Model):
    """Portfolio video for artisan (max 2 per profile)"""
    artisan = models.ForeignKey(ArtisanProfile, on_delete=models.CASCADE, related_name='work_videos')
    video = models.FileField(upload_to='artisan_work_videos/', null=True, blank=True)
    video_url = models.URLField(blank=True, help_text="Or link to video (YouTube, etc.)")
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"Video {self.order} for {self.artisan.user.username}"


class ClientRequest(models.Model):
    """Request from a client looking for an artisan (skill + location)"""
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='artisan_client_requests')
    country = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    skill = models.ForeignKey(ArtisanSkill, on_delete=models.CASCADE, related_name='client_requests')
    client_name = models.CharField(max_length=200)
    client_email = models.EmailField()
    client_phone = models.CharField(max_length=30)
    message = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('open', 'Open'),
            ('contacted', 'Contacted'),
            ('closed', 'Closed'),
        ],
        default='open',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['skill', 'state', 'city']),
            models.Index(fields=['client', '-created_at']),
        ]

    def __str__(self):
        return f"{self.client.username} needs {self.skill.name} in {self.city}, {self.state}"


class ClientRequestApplication(models.Model):
    """Artisan applies to a client request (job). Client gets notification + email."""
    client_request = models.ForeignKey(ClientRequest, on_delete=models.CASCADE, related_name='applications')
    artisan = models.ForeignKey(User, on_delete=models.CASCADE, related_name='artisan_applications')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = [['client_request', 'artisan']]
        indexes = [
            models.Index(fields=['client_request']),
            models.Index(fields=['artisan', '-created_at']),
        ]

    def __str__(self):
        return f"{self.artisan.username} applied to {self.client_request}"


# ============================================================================
# SERVICE USER PROFILE (Upwork-style)
# ============================================================================

class ServiceProfile(models.Model):
    """Extended profile for users in the services marketplace"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='service_profile')
    bio = models.TextField(blank=True, help_text="Professional bio for services")
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    hourly_rate_currency = models.ForeignKey('Currency', on_delete=models.SET_NULL, null=True, blank=True, related_name='service_profiles')
    availability = models.CharField(
        max_length=20,
        choices=[
            ('available', 'Available'),
            ('busy', 'Busy'),
            ('unavailable', 'Unavailable'),
        ],
        default='available'
    )
    completed_jobs_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of completed jobs (updated when admin marks jobs as completed)"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Service Profile for {self.user.username}"
    
    def update_completed_jobs_count(self):
        """Update completed jobs count from GigApplication and JobApplication"""
        from django.apps import apps
        GigApplication = apps.get_model('network', 'GigApplication')
        JobApplication = apps.get_model('network', 'JobApplication')
        
        gig_completed = GigApplication.objects.filter(
            freelancer=self.user,
            is_completed=True
        ).count()
        job_completed = JobApplication.objects.filter(
            applicant=self.user,
            is_completed=True
        ).count()
        self.completed_jobs_count = gig_completed + job_completed
        self.save(update_fields=['completed_jobs_count'])


class ServiceSkill(models.Model):
    """Skills that a user has for services"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='service_skills')
    skill_name = models.CharField(max_length=100)
    proficiency_level = models.CharField(
        max_length=20,
        choices=[
            ('beginner', 'Beginner'),
            ('intermediate', 'Intermediate'),
            ('advanced', 'Advanced'),
            ('expert', 'Expert'),
        ],
        default='intermediate'
    )
    years_of_experience = models.PositiveIntegerField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'skill_name')
        ordering = ['-proficiency_level', 'skill_name']
    
    def __str__(self):
        return f"{self.user.username} - {self.skill_name} ({self.get_proficiency_level_display()})"


class ServicePortfolio(models.Model):
    """Portfolio items showing work done by user"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='service_portfolio')
    title = models.CharField(max_length=200)
    description = models.TextField(help_text="Description of the work done")
    project_url = models.URLField(blank=True, null=True)
    related_gig = models.ForeignKey(
        'Gig',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='portfolio_items',
        help_text="Link to the gig this portfolio item is from"
    )
    related_job = models.ForeignKey(
        'JobListing',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='portfolio_items',
        help_text="Link to the job this portfolio item is from"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"


class ServicePortfolioImage(models.Model):
    """Images for portfolio items"""
    portfolio = models.ForeignKey(ServicePortfolio, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='service_portfolio/')
    caption = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order', 'id']
    
    def __str__(self):
        return f"Image for {self.portfolio.title}"


class ServiceReview(models.Model):
    """Reviews for users in the services marketplace"""
    reviewer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='service_reviews_given',
        help_text="User who wrote the review"
    )
    reviewed_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='service_reviews',
        help_text="User being reviewed"
    )
    rating = models.IntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Rating from 1 to 5"
    )
    comment = models.TextField(help_text="Review comment")
    moderation_removed = models.BooleanField(default=False, help_text="Hidden when True (admin moderation)")
    moderation_notes = models.TextField(blank=True)
    related_gig = models.ForeignKey(
        'Gig',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviews',
        help_text="Gig this review is for"
    )
    related_job = models.ForeignKey(
        'JobListing',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviews',
        help_text="Job this review is for"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('reviewer', 'reviewed_user', 'related_gig', 'related_job')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Review by {self.reviewer.username} for {self.reviewed_user.username}"


# ============================================================================
# UGC MODERATION: BLOCKS, REPORTS, FEED HIDING
# ============================================================================


class UserBlock(models.Model):
    """A user hides another user from their experience (symmetric feed hiding)."""

    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocks_initiated')
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocks_received')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('blocker', 'blocked')
        indexes = [
            models.Index(fields=['blocker', 'blocked']),
        ]

    def __str__(self):
        return f"{self.blocker.username} blocked {self.blocked.username}"


class UserHiddenContent(models.Model):
    """Per-user hide from feed (e.g. after reporting), until content is removed by moderators."""

    CONTENT_TYPES = [
        ('post', 'Post'),
        ('reel', 'Reel'),
        ('story', 'Story'),
        ('product', 'Product'),
        ('product_review', 'Product Review'),
        ('service_review', 'Service Review'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hidden_feed_items')
    content_type = models.CharField(max_length=32, choices=CONTENT_TYPES)
    object_id = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'content_type', 'object_id')
        indexes = [
            models.Index(fields=['user', 'content_type']),
        ]


class ContentReport(models.Model):
    """User-submitted report for posts, reels, products, or reviews."""

    CATEGORY_CHOICES = [
        ('spam', 'Spam'),
        ('harassment', 'Harassment or bullying'),
        ('hate', 'Hate speech'),
        ('violence', 'Violence or threats'),
        ('sexual', 'Sexual content'),
        ('illegal', 'Illegal activity'),
        ('scam', 'Scam or fraud'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending review'),
        ('no_violation', 'No policy violation'),
        ('removed', 'Content removed'),
        ('user_warned', 'User warned'),
        ('user_removed', 'User removed from platform'),
    ]

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='content_reports_submitted')
    reported_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='content_reports_against',
        help_text='Author of the reported content',
    )
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default='other')
    description = models.TextField(blank=True)

    post = models.ForeignKey(Post, null=True, blank=True, on_delete=models.CASCADE, related_name='content_reports')
    reel = models.ForeignKey(Reel, null=True, blank=True, on_delete=models.CASCADE, related_name='content_reports')
    product = models.ForeignKey('Product', null=True, blank=True, on_delete=models.CASCADE, related_name='content_reports')
    product_review = models.ForeignKey('Review', null=True, blank=True, on_delete=models.CASCADE, related_name='content_reports')
    service_review = models.ForeignKey('ServiceReview', null=True, blank=True, on_delete=models.CASCADE, related_name='content_reports')

    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default='pending')
    resolution_message = models.TextField(blank=True, help_text='Sent to reporter when resolved')
    resolved_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['reported_user', '-created_at']),
        ]

    def __str__(self):
        return f"Report #{self.id} by {self.reporter.username} ({self.get_category_display()})"


# ============================================================================
# POLICY ACCEPTANCE AND SAFETY TRACKING
# ============================================================================

class PlatformPolicyAcceptance(models.Model):
    """Track user acceptance of platform policies (anti-fraud warnings)"""
    POLICY_TYPE_CHOICES = [
        ('gig_application', 'Gig Application'),
        ('gig_acceptance', 'Gig Acceptance'),
        ('job_application', 'Job Application'),
        ('general', 'General Platform Policy'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='policy_acceptances')
    policy_type = models.CharField(max_length=30, choices=POLICY_TYPE_CHOICES)
    
    # Reference to related entity (gig, job, etc.)
    related_gig = models.ForeignKey(Gig, on_delete=models.CASCADE, null=True, blank=True, related_name='policy_acceptances')
    related_job = models.ForeignKey(JobListing, on_delete=models.CASCADE, null=True, blank=True, related_name='policy_acceptances')
    
    # Acceptance Details
    accepted_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # Warning Message Displayed
    warning_message_shown = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-accepted_at']
        indexes = [
            models.Index(fields=['user', 'policy_type']),
        ]
    
    def __str__(self):
        return f"{self.user.username} accepted {self.get_policy_type_display()} at {self.accepted_at}"


class FraudReport(models.Model):
    """Report attempts to move communication/payments outside platform"""
    REPORT_TYPE_CHOICES = [
        ('off_platform_payment', 'Off-Platform Payment Request'),
        ('off_platform_communication', 'Off-Platform Communication Request'),
        ('suspicious_behavior', 'Suspicious Behavior'),
        ('scam', 'Scam/Fraud'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('investigating', 'Under Investigation'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    ]
    
    # Reporter Information
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='fraud_reports_filed')
    
    # Reported User/Entity
    reported_user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='fraud_reports_against',
        null=True,
        blank=True
    )
    
    # Related Entities
    related_gig = models.ForeignKey(Gig, on_delete=models.CASCADE, null=True, blank=True, related_name='fraud_reports')
    related_job = models.ForeignKey(JobListing, on_delete=models.CASCADE, null=True, blank=True, related_name='fraud_reports')
    
    # Report Details
    report_type = models.CharField(max_length=30, choices=REPORT_TYPE_CHOICES)
    description = models.TextField()
    evidence = models.TextField(blank=True, help_text="Screenshots, messages, etc. (stored as text/JSON)")
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['reporter', '-created_at']),
        ]
    
    def __str__(self):
        return f"Fraud Report by {self.reporter.username} - {self.get_report_type_display()}"


# ============================================================================
# ESCROW PAYMENT TRACKING
# ============================================================================

class EscrowTransaction(models.Model):
    """Track escrow payments for gigs"""
    STATUS_CHOICES = [
        ('pending', 'Pending Payment'),
        ('held', 'Funds Held'),
        ('released_to_freelancer', 'Released to Freelancer'),
        ('refunded_to_client', 'Refunded to Client'),
        ('failed', 'Payment Failed'),
    ]
    
    gig = models.OneToOneField(Gig, on_delete=models.CASCADE, related_name='escrow_transaction')
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='escrow_transactions_as_client')
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='escrow_transactions_as_freelancer')
    
    # Amount (amount = total charged to client; quote_amount = agreed job price)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    quote_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    platform_fee = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    artisan_quote = models.ForeignKey(
        'ArtisanQuote',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='escrow_transactions',
    )
    currency = models.ForeignKey('Currency', on_delete=models.SET_NULL, null=True)
    
    # Flutterwave Transaction Details
    flutterwave_tx_ref = models.CharField(max_length=255, unique=True)
    flutterwave_transaction_id = models.CharField(max_length=255, blank=True, null=True)
    
    # Status
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='pending')
    
    # Release/Refund Information
    released_at = models.DateTimeField(null=True, blank=True)
    refunded_at = models.DateTimeField(null=True, blank=True)
    release_reason = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Escrow for {self.gig.title} - {self.get_status_display()}"


# ============================================================================
# CROWDFUNDING SYSTEM (GoFundMe-like)
# ============================================================================

class CampaignCategory(models.Model):
    """Categories for crowdfunding campaigns"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Icon class name or emoji")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Campaign Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Campaign(models.Model):
    """Crowdfunding campaign"""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending_review', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('suspended', 'Suspended'),
        ('completed', 'Completed'),
    ]
    
    # Basic Information
    title = models.CharField(max_length=200)
    description = models.TextField(help_text="Campaign story/description")
    category = models.ForeignKey('CampaignCategory', on_delete=models.SET_NULL, null=True, related_name='campaigns')
    
    # Creator
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_campaigns')
    
    # Financial Goals
    target_amount = models.DecimalField(max_digits=15, decimal_places=2, help_text="Target fundraising amount")
    currency = models.ForeignKey('Currency', on_delete=models.SET_NULL, null=True, related_name='campaigns')
    
    # Timeline
    end_date = models.DateTimeField(help_text="Campaign end date")
    
    # Status & Verification
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    is_verified = models.BooleanField(default=False, help_text="Verified badge from admin")
    
    # Admin Approval Metadata
    approved_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='approved_campaigns',
        limit_choices_to={'is_staff': True}
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    admin_approval_notes = models.TextField(blank=True, help_text="Admin notes during approval")
    
    # Rejection/Suspension Metadata
    rejected_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rejected_campaigns',
        limit_choices_to={'is_staff': True}
    )
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    suspended_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='suspended_campaigns',
        limit_choices_to={'is_staff': True}
    )
    suspended_at = models.DateTimeField(null=True, blank=True)
    suspension_reason = models.TextField(blank=True)
    
    # Fraud Signals
    fraud_score = models.IntegerField(default=0, help_text="Calculated fraud risk score")
    is_flagged = models.BooleanField(default=False)
    flag_reason = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['creator', '-created_at']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['is_verified', 'status']),
        ]
    
    def __str__(self):
        return f"{self.title} by {self.creator.username} - {self.get_status_display()}"
    
    @property
    def total_raised(self):
        """Calculate total raised from confirmed donations"""
        from django.db.models import Sum
        return self.donations.filter(status='confirmed').aggregate(
            total=Sum('amount')
        )['total'] or 0
    
    @property
    def progress_percentage(self):
        """Calculate fundraising progress percentage"""
        if self.target_amount == 0:
            return 0
        return min(100, (float(self.total_raised) / float(self.target_amount)) * 100)
    
    @property
    def donor_count(self):
        """Count unique donors"""
        return self.donations.filter(status='confirmed', is_anonymous=False).values('donor').distinct().count()
    
    def can_receive_donations(self):
        """Check if campaign can receive donations"""
        return self.status == 'approved' and not self.is_flagged


class CampaignEvidence(models.Model):
    """Evidence documents for campaign verification"""
    EVIDENCE_TYPE_CHOICES = [
        ('image', 'Image'),
        ('pdf', 'PDF Document'),
        ('link', 'External Link'),
    ]
    
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='evidence')
    evidence_type = models.CharField(max_length=20, choices=EVIDENCE_TYPE_CHOICES)
    
    # For images and PDFs
    file = models.FileField(upload_to='campaign_evidence/', null=True, blank=True)
    
    # For external links
    link_url = models.URLField(blank=True, help_text="External evidence link")
    link_description = models.CharField(max_length=200, blank=True)
    
    # Metadata
    description = models.TextField(blank=True, help_text="Description of this evidence")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"Evidence for {self.campaign.title} - {self.get_evidence_type_display()}"


class CampaignEscrow(models.Model):
    """Escrow balance tracking for campaigns"""
    campaign = models.OneToOneField(Campaign, on_delete=models.CASCADE, related_name='escrow_balance')
    
    # Balance tracking
    total_donations = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_withdrawn = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    available_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Status
    is_frozen = models.BooleanField(default=False, help_text="Admin can freeze funds")
    frozen_at = models.DateTimeField(null=True, blank=True)
    frozen_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='frozen_campaign_escrows',
        limit_choices_to={'is_staff': True}
    )
    freeze_reason = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Escrow for {self.campaign.title} - Balance: {self.available_balance}"
    
    def update_balance(self):
        """Recalculate balance from donations and withdrawals"""
        from django.db.models import Sum
        confirmed_total = self.campaign.donations.filter(status='confirmed').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        withdrawn_total = self.campaign.withdrawals.filter(status='approved').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        self.total_donations = confirmed_total
        self.total_withdrawn = withdrawn_total
        self.available_balance = confirmed_total - withdrawn_total
        self.save()


class Donation(models.Model):
    """Donation to a campaign"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='donations')
    donor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='donations')
    
    # Amount
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Anonymity
    is_anonymous = models.BooleanField(default=False)
    
    # Payment Details
    flutterwave_tx_ref = models.CharField(max_length=255, unique=True)
    flutterwave_transaction_id = models.CharField(max_length=255, blank=True, null=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # User Consent
    consent_accepted = models.BooleanField(default=False)
    consent_accepted_at = models.DateTimeField(null=True, blank=True)
    
    # Message/Note (optional)
    message = models.TextField(blank=True, help_text="Optional message from donor")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['campaign', '-created_at']),
            models.Index(fields=['donor', '-created_at']),
            models.Index(fields=['status', '-created_at']),
        ]
        # Prevent duplicate payments
        unique_together = ('campaign', 'donor', 'flutterwave_tx_ref')
    
    def __str__(self):
        donor_name = "Anonymous" if self.is_anonymous else self.donor.username
        return f"{donor_name} donated {self.amount} to {self.campaign.title}"


class WithdrawalRequest(models.Model):
    """Withdrawal request from campaign owner"""
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='withdrawals')
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawal_requests')
    
    # Amount
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.ForeignKey('Currency', on_delete=models.SET_NULL, null=True)
    
    # Request Details
    reason = models.TextField(help_text="Reason for withdrawal request")
    bank_account_details = models.JSONField(help_text="Bank account details for withdrawal", default=dict, blank=True)
    
    # Admin Review
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_withdrawals',
        limit_choices_to={'is_staff': True}
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    admin_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Processing
    processed_at = models.DateTimeField(null=True, blank=True)
    transaction_reference = models.CharField(max_length=255, blank=True, help_text="Payment processor transaction ID")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['campaign', 'status']),
        ]
    
    def __str__(self):
        return f"Withdrawal request for {self.campaign.title} - {self.amount} ({self.get_status_display()})"


class CampaignUpdate(models.Model):
    """Updates posted by campaign owner"""
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='updates')
    posted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='campaign_updates')
    
    title = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Update for {self.campaign.title} - {self.created_at}"


class CampaignUpdateImage(models.Model):
    """Images attached to campaign updates"""
    update = models.ForeignKey(CampaignUpdate, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='campaign_updates/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Update image - {self.uploaded_at}"


class CampaignComment(models.Model):
    """Comments from donors/supporters"""
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='comments')
    commenter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='campaign_comments')
    
    content = models.TextField()
    is_anonymous = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['campaign', '-created_at']),
        ]
    
    def __str__(self):
        commenter_name = "Anonymous" if self.is_anonymous else self.commenter.username
        return f"Comment by {commenter_name} on {self.campaign.title}"


class CampaignReport(models.Model):
    """User reports against campaigns"""
    REPORT_TYPE_CHOICES = [
        ('fraud', 'Fraud'),
        ('inappropriate', 'Inappropriate Content'),
        ('scam', 'Scam'),
        ('misleading', 'Misleading Information'),
        ('other', 'Other'),
    ]
    
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='campaign_reports')
    
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES)
    description = models.TextField(help_text="Details about the report")
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending Review'),
            ('under_review', 'Under Review'),
            ('resolved', 'Resolved'),
            ('dismissed', 'Dismissed'),
        ],
        default='pending'
    )
    admin_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_campaign_reports',
        limit_choices_to={'is_staff': True}
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['campaign', '-created_at']),
        ]
    
    def __str__(self):
        return f"Report by {self.reporter.username} on {self.campaign.title} - {self.get_report_type_display()}"


class CampaignAdminAction(models.Model):
    """Audit trail for admin actions on campaigns"""
    ACTION_TYPE_CHOICES = [
        ('approved', 'Approved Campaign'),
        ('rejected', 'Rejected Campaign'),
        ('suspended', 'Suspended Campaign'),
        ('unsuspended', 'Unsuspended Campaign'),
        ('verified', 'Verified Campaign'),
        ('frozen_funds', 'Frozen Funds'),
        ('unfrozen_funds', 'Unfrozen Funds'),
        ('approved_withdrawal', 'Approved Withdrawal'),
        ('rejected_withdrawal', 'Rejected Withdrawal'),
        ('flagged', 'Flagged Campaign'),
        ('unflagged', 'Unflagged Campaign'),
    ]
    
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='admin_actions')
    admin = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='campaign_admin_actions')
    action_type = models.CharField(max_length=30, choices=ACTION_TYPE_CHOICES)
    
    notes = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True, help_text="Additional action metadata")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['campaign', '-created_at']),
            models.Index(fields=['admin', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_action_type_display()} on {self.campaign.title} by {self.admin.username if self.admin else 'System'}"


class CommunityBotAccount(models.Model):
    """Backend-only community personas for scheduled posts (not staff accounts)."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="community_bot")
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = "Community bot account"
        verbose_name_plural = "Community bot accounts"

    def __str__(self):
        return self.user.username


class CommunityScheduledPost(models.Model):
    """Queued post copy; published by Celery at scheduled_at (Africa/Lagos slots)."""

    class Slot(models.TextChoices):
        MORNING = "morning", "Morning"
        EVENING = "evening", "Evening"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PUBLISHING = "publishing", "Publishing"
        PUBLISHED = "published", "Published"
        FAILED = "failed", "Failed"

    author = models.ForeignKey(
        CommunityBotAccount,
        on_delete=models.CASCADE,
        related_name="scheduled_posts",
    )
    content = models.TextField()
    slot = models.CharField(max_length=16, choices=Slot.choices)
    scheduled_at = models.DateTimeField(db_index=True)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    published_post = models.ForeignKey(
        Post,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="community_scheduled_source",
    )
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scheduled_at"]
        verbose_name = "Community scheduled post"
        verbose_name_plural = "Community scheduled posts"
        indexes = [
            models.Index(fields=["status", "scheduled_at"]),
            models.Index(fields=["slot", "scheduled_at"]),
        ]

    def __str__(self):
        return f"{self.author.user.username} @ {self.scheduled_at:%Y-%m-%d %H:%M} ({self.status})"


class VolunteerApplication(models.Model):
    """Public applications from people who want to help build 1448."""

    STATUS_CHOICES = [
        ("new", "New"),
        ("reviewing", "Reviewing"),
        ("contacted", "Contacted"),
        ("accepted", "Accepted"),
        ("declined", "Declined"),
    ]

    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    location = models.CharField(max_length=160, blank=True)
    offices = models.JSONField(default=list)
    roles = models.JSONField(default=list)
    portfolio_url = models.URLField(blank=True)
    availability = models.CharField(max_length=120, blank=True)
    motivation = models.TextField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="new", db_index=True)
    admin_notes = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} — {self.email}"


from network.models_ops import ErrorEvent, ErrorIssue  # noqa: E402,F401
from network.models_auction import (  # noqa: E402,F401
    AuctionBid,
    AuctionBidderStatus,
    AuctionLot,
    AuctionLotImage,
    AuctionLotView,
    AuctionModerationEvent,
    AuctionSettlement,
    AuctionWatch,
    AuctionWeek,
)