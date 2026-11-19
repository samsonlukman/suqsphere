from rest_framework import serializers
from network.models import *
from django.conf import settings as django_settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone


def _ensure_media_https(url):
    """Force https for media URLs on production domain (e.g. fourteenfortyeight.com)."""
    if not url or not isinstance(url, str) or not url.startswith('http://'):
        return url
    host = getattr(django_settings, 'FRONTEND_URL', '') or 'https://fourteenfortyeight.com'
    domain = host.replace('https://', '').replace('http://', '').rstrip('/').split('/')[0]
    if domain and domain in url:
        return 'https://' + url[7:]
    return url


class UserSerializer(serializers.ModelSerializer):
    profile_pics = serializers.SerializerMethodField()
    state_display = serializers.CharField(source='get_state_display', read_only=True)
    verification_level_display = serializers.CharField(source='get_verification_level_display', read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'first_name', 'last_name', 'username', 'email', 'profile_pics', 'about',
            'phone_number', 'date_joined', 'city', 'state', 'state_display', 'country',
            'verified', 'verified_at', 'verification_level', 'verification_level_display',
        ]

    def to_representation(self, instance):
        """
        Default to safe public profile data.
        Private fields are only returned for:
        - the same authenticated user, or
        - staff users, or
        - explicit serializer context: include_private_user_fields=True
        """
        data = super().to_representation(instance)
        request = self.context.get('request')
        include_private = bool(self.context.get('include_private_user_fields'))

        is_self = bool(
            request and
            getattr(request, 'user', None) and
            request.user.is_authenticated and
            request.user.id == instance.id
        )
        is_staff = bool(
            request and
            getattr(request, 'user', None) and
            request.user.is_authenticated and
            request.user.is_staff
        )

        if not (include_private or is_self or is_staff):
            for field in (
                'email',
                'phone_number',
                'date_joined',
                'verified_at',
                'verification_level',
                'verification_level_display',
                'state',
                'state_display',
                'country',
            ):
                data.pop(field, None)
            if data.get('about'):
                from network.utils.pii_redaction import redact_public_contact_info
                data['about'] = redact_public_contact_info(data['about'])

        return data
    
    def get_profile_pics(self, obj):
        if obj.profile_pics:
            request = self.context.get('request')
            if request:
                url = request.build_absolute_uri(obj.profile_pics.url)
                return _ensure_media_https(url)
            return obj.profile_pics.url
        return None

class RecursiveField(serializers.Serializer):
    def to_representation(self, value):
        # This points back to the serializer that holds this field
        # allowing it to recursively serialize child comments
        serializer = self.parent.parent.__class__(value, context=self.context)
        return serializer.data


class FollowSerializer(serializers.ModelSerializer):
    follower = UserSerializer()
    following = UserSerializer()

    class Meta:
        model = Follow
        fields = ['id', 'follower', 'following']

#For messages
class FriendsSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'profile_pics']


class FriendRequestSerializer(serializers.ModelSerializer):
    requester = UserSerializer(read_only=True)
    requested = UserSerializer(read_only=True)
    
    class Meta:
        model = FriendRequest
        fields = ['id', 'requester', 'requested', 'status', 'created_at', 'updated_at']
        read_only_fields = ['status', 'created_at', 'updated_at']

class MessageSerializer(serializers.ModelSerializer):
    sender = UserSerializer(read_only=True)
    content = serializers.SerializerMethodField()
    is_deleted = serializers.SerializerMethodField()
    reply_to = serializers.SerializerMethodField()
    reactions = serializers.SerializerMethodField()
    my_reaction = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id', 'sender', 'content', 'timestamp', 'edited_at',
            'is_deleted', 'reply_to', 'reactions', 'my_reaction',
        ]

    def get_content(self, obj):
        return '' if obj.deleted_at or obj.is_e2ee else obj.content

    def get_is_deleted(self, obj):
        return bool(obj.deleted_at)

    def get_reply_to(self, obj):
        from network.chat_service import reply_preview
        return reply_preview(obj)

    def get_reactions(self, obj):
        from network.chat_service import reaction_counts
        counts, _ = reaction_counts(obj, self.context.get('request') and self.context['request'].user)
        return counts

    def get_my_reaction(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        from network.chat_service import reaction_counts
        _, mine = reaction_counts(obj, user if user and getattr(user, 'is_authenticated', False) else None)
        return mine

    def to_representation(self, instance):
        data = super().to_representation(instance)
        from network.chat_service import reaction_counts, reply_preview
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        viewer = user if user and getattr(user, 'is_authenticated', False) else None
        counts, mine = reaction_counts(instance, viewer)
        data['reply_to'] = reply_preview(instance)
        data['reactions'] = counts
        data['my_reaction'] = mine
        data['is_deleted'] = bool(instance.deleted_at)
        data['is_e2ee'] = bool(instance.is_e2ee)
        data['ciphertext'] = '' if instance.deleted_at else (instance.ciphertext or '')
        data['e2ee_nonce'] = '' if instance.deleted_at else (instance.e2ee_nonce or '')
        data['content'] = '' if instance.deleted_at or instance.is_e2ee else instance.content
        from network.chat_service import attachment_payload, story_reply_payload
        data['story_reply'] = None if instance.deleted_at else story_reply_payload(instance, request)
        data['attachment'] = None if instance.deleted_at else attachment_payload(instance, request)
        return data

class ConversationSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)
    
    class Meta:
        model = Conversation
        fields = ['id', 'messages']


class GroupSerializer(serializers.ModelSerializer):
    members = UserSerializer(many=True, read_only=True)
    image_url = serializers.SerializerMethodField()
    category_name = serializers.CharField(source='category.name', read_only=True, allow_null=True)

    class Meta:
        model = Group
        fields = [
            'id', 'name', 'description', 'members', 'slug', 'image_url',
            'category_name', 'created_at', 'creator',
        ]

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get('request')
        if request:
            return _ensure_media_https(request.build_absolute_uri(obj.image.url))
        return obj.image.url


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    post = serializers.PrimaryKeyRelatedField(queryset=Post.objects.all(), write_only=True, required=False)
    likes_count = serializers.SerializerMethodField()
    liked_by_me = serializers.SerializerMethodField()
    replies = RecursiveField(many=True, read_only=True)
    tagged_users = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'author', 'post', 'message', 'timestamp', 'parent', 'likes_count', 'liked_by_me', 'replies', 'tagged_users']
        read_only_fields = ['timestamp', 'likes_count', 'liked_by_me', 'replies']
        extra_kwargs = {
            'parent': {'required': False, 'allow_null': True}
        }

    def validate(self, data):
        # For creation, post is required
        if self.instance is None and 'post' not in data:
            raise serializers.ValidationError({'post': 'This field is required.'})
        # For creation, message is required
        if self.instance is None and not data.get('message'):
            raise serializers.ValidationError({'message': 'This field is required.'})
        # For update, message should be provided
        if self.instance is not None and 'message' in data and not data['message']:
            raise serializers.ValidationError({'message': 'This field cannot be empty.'})
        if "message" in data and data["message"] is not None:
            from network.utils.content_filter import validate_user_text
            from network.utils.html_sanitize import sanitize_user_text

            err = validate_user_text(data["message"])
            if err:
                raise serializers.ValidationError(err.get("detail", "Invalid content"))
            data["message"] = sanitize_user_text(data["message"], max_length=10000)
        return data

    def get_likes_count(self, obj):
        return obj.comment_likes.count()

    def get_liked_by_me(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.comment_likes.filter(user=request.user).exists()
        return False

    def get_tagged_users(self, obj):
        """Return mentioned users so the app can link @username to their profile."""
        tags = getattr(obj, 'tagged_users', None)
        if tags is None:
            return []
        return [
            {'id': t.tagged_user.id, 'username': t.tagged_user.username}
            for t in tags.select_related('tagged_user').all()
        ]


class PostImageSerializer(serializers.ModelSerializer):
    post_image = serializers.SerializerMethodField()

    class Meta:
        model = PostImage
        fields = ['id', 'post_image']

    def get_post_image(self, obj):
        return obj.post_image.url


class PostSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    post_images = PostImageSerializer(many=True, read_only=True)
    comments = CommentSerializer(many=True, read_only=True, source='postComment')
    tagged_users = serializers.SerializerMethodField()
    total_likes = serializers.SerializerMethodField()
    total_sads = serializers.SerializerMethodField()
    total_loves = serializers.SerializerMethodField()
    total_hahas = serializers.SerializerMethodField()
    total_shocks = serializers.SerializerMethodField()
    total_reactions = serializers.SerializerMethodField()
    total_comments = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            'id', 'user', 'postContent', 'timestamp', 'post_images',
            'comments', 'tagged_users', 'total_likes', 'total_sads', 'total_loves',
            'total_hahas', 'total_shocks', 'total_reactions', 'total_comments',
            
        ]
    
    def get_tagged_users(self, obj):
        """Return list of tagged users with their details"""
        tagged_users = obj.tagged_users.all()
        return [
            {
                'id': tag.tagged_user.id,
                'username': tag.tagged_user.username,
                'first_name': tag.tagged_user.first_name,
                'last_name': tag.tagged_user.last_name,
                'profile_pics': tag.tagged_user.profile_pics.url if tag.tagged_user.profile_pics else None,
            }
            for tag in tagged_users
        ]

    def get_total_likes(self, obj):
        if "total_likes" in obj.__dict__:
            return obj.__dict__["total_likes"]
        return obj.post_like.count()

    def get_total_sads(self, obj):
        if "total_sads" in obj.__dict__:
            return obj.__dict__["total_sads"]
        return obj.postSad.count()

    def get_total_loves(self, obj):
        if "total_loves" in obj.__dict__:
            return obj.__dict__["total_loves"]
        return obj.postLove.count()

    def get_total_hahas(self, obj):
        if "total_hahas" in obj.__dict__:
            return obj.__dict__["total_hahas"]
        return obj.postHaha.count()

    def get_total_shocks(self, obj):
        if "total_shocks" in obj.__dict__:
            return obj.__dict__["total_shocks"]
        return obj.postShock.count()

    def get_total_reactions(self, obj):
        d = obj.__dict__
        if "total_likes" in d:
            base = (
                (d.get("total_likes") or 0)
                + (d.get("total_sads") or 0)
                + (d.get("total_loves") or 0)
                + (d.get("total_hahas") or 0)
                + (d.get("total_shocks") or 0)
            )
        else:
            base = (
                obj.post_like.count()
                + obj.postSad.count()
                + obj.postLove.count()
                + obj.postHaha.count()
                + obj.postShock.count()
            )
        boost = getattr(obj, "reaction_display_boost", 0) or 0
        return base + boost

    def get_total_comments(self, obj):
        if "total_comments" in obj.__dict__:
            return obj.__dict__["total_comments"]
        return obj.postComment.count()


class FeedPostSerializer(serializers.ModelSerializer):
    """Compact post payload for the web feed: no nested comments or extra counts."""

    user = UserSerializer(read_only=True)
    post_images = PostImageSerializer(many=True, read_only=True)
    total_comments = serializers.SerializerMethodField()
    total_reactions = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "user",
            "postContent",
            "timestamp",
            "post_images",
            "total_comments",
            "total_reactions",
        ]

    def get_total_comments(self, obj):
        if "total_comments" in obj.__dict__:
            return obj.__dict__["total_comments"]
        return obj.postComment.count()

    def get_total_reactions(self, obj):
        d = obj.__dict__
        if "total_likes" in d:
            return (
                (d.get("total_likes") or 0)
                + (d.get("total_sads") or 0)
                + (d.get("total_loves") or 0)
                + (d.get("total_hahas") or 0)
                + (d.get("total_shocks") or 0)
                + (getattr(obj, "reaction_display_boost", 0) or 0)
            )
        return (
            obj.post_like.count()
            + obj.postSad.count()
            + obj.postLove.count()
            + obj.postHaha.count()
            + obj.postShock.count()
            + (getattr(obj, "reaction_display_boost", 0) or 0)
        )


# Reels Serializers
class ReelCommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    reel = serializers.PrimaryKeyRelatedField(queryset=Reel.objects.all(), write_only=True, required=False)
    likes_count = serializers.SerializerMethodField()
    liked_by_me = serializers.SerializerMethodField()
    replies = RecursiveField(many=True, read_only=True)

    class Meta:
        model = ReelComment
        fields = ['id', 'author', 'reel', 'message', 'timestamp', 'parent', 'likes_count', 'liked_by_me', 'replies']
        read_only_fields = ['timestamp', 'likes_count', 'liked_by_me', 'replies']
        extra_kwargs = {
            'parent': {'required': False, 'allow_null': True}
        }

    def validate(self, data):
        if self.instance is None and 'reel' not in data:
            raise serializers.ValidationError({'reel': 'This field is required.'})
        if self.instance is None and not data.get('message'):
            raise serializers.ValidationError({'message': 'This field is required.'})
        if self.instance is not None and 'message' in data and not data['message']:
            raise serializers.ValidationError({'message': 'This field cannot be empty.'})
        if "message" in data and data["message"] is not None:
            from network.utils.content_filter import validate_user_text
            from network.utils.html_sanitize import sanitize_user_text

            err = validate_user_text(data["message"])
            if err:
                raise serializers.ValidationError(err.get("detail", "Invalid content"))
            data["message"] = sanitize_user_text(data["message"], max_length=10000)
        return data

    def get_likes_count(self, obj):
        # For now, reels don't have comment likes, but keeping structure for future
        return 0

    def get_liked_by_me(self, obj):
        # For now, reels don't have comment likes, but keeping structure for future
        return False


class ReelSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    video = serializers.SerializerMethodField()
    thumbnail = serializers.SerializerMethodField()
    total_likes = serializers.SerializerMethodField()
    total_comments = serializers.SerializerMethodField()
    liked_by_me = serializers.SerializerMethodField()
    comments = ReelCommentSerializer(many=True, read_only=True, source='reel_comments')

    class Meta:
        model = Reel
        fields = [
            'id', 'user', 'video', 'thumbnail', 'caption', 'timestamp', 'duration',
            'total_likes', 'total_comments', 'liked_by_me', 'comments',
            'view_count', 'share_count',
        ]
        read_only_fields = ['user', 'timestamp', 'total_likes', 'total_comments', 'liked_by_me', 'view_count', 'share_count']

    def get_video(self, obj):
        if obj.video:
            request = self.context.get('request')
            from django.conf import settings
            
            # Get the video file URL (relative path like /media/reels/videos/file.mp4)
            video_path = obj.video.url
            
            # If it's already an absolute URL, return it (force https for production domain)
            if video_path.startswith(('http://', 'https://')):
                return _ensure_media_https(video_path)
            
            # Build absolute URL
            if request:
                video_url = request.build_absolute_uri(video_path)
                video_url = _ensure_media_https(video_url)
            elif settings.MEDIA_URL_FULL:
                # Fallback: use settings in production when request is not available
                # Remove leading slash and MEDIA_URL prefix if present
                clean_path = video_path.lstrip('/')
                if clean_path.startswith('media/'):
                    clean_path = clean_path[6:]  # Remove 'media/' prefix
                video_url = f"{settings.MEDIA_URL_FULL.rstrip('/')}/{clean_path}"
            else:
                # Last resort: try to build from FRONTEND_URL
                if hasattr(settings, 'FRONTEND_URL') and settings.FRONTEND_URL:
                    clean_path = video_path.lstrip('/')
                    video_url = f"{settings.FRONTEND_URL.rstrip('/')}/{clean_path}"
                else:
                    video_url = video_path
            
            return _ensure_media_https(video_url)
        return None

    def get_thumbnail(self, obj):
        if obj.thumbnail:
            request = self.context.get('request')
            from django.conf import settings
            url = obj.thumbnail.url
            if url.startswith(('http://', 'https://')):
                return _ensure_media_https(url)
            if request:
                return _ensure_media_https(request.build_absolute_uri(url))
            if getattr(settings, 'MEDIA_URL_FULL', None):
                clean_path = url.lstrip('/')
                if clean_path.startswith('media/'):
                    clean_path = clean_path[6:]
                return _ensure_media_https(f"{settings.MEDIA_URL_FULL.rstrip('/')}/{clean_path}")
            if getattr(settings, 'FRONTEND_URL', None):
                clean_path = url.lstrip('/')
                return _ensure_media_https(f"{settings.FRONTEND_URL.rstrip('/')}/{clean_path}")
            return url
        return None

    def get_total_likes(self, obj):
        return obj.reel_likes.count()

    def get_total_comments(self, obj):
        return obj.reel_comments.count()

    def get_liked_by_me(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.reel_likes.filter(user=request.user).exists()
        return False


class StorySerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    media_url = serializers.SerializerMethodField()
    preview_url = serializers.SerializerMethodField()
    view_count = serializers.SerializerMethodField()
    viewed_by_me = serializers.SerializerMethodField()
    my_reaction = serializers.SerializerMethodField()
    reaction_counts = serializers.SerializerMethodField()
    reaction_list = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Story
        fields = [
            "id",
            "user",
            "media_url",
            "preview_url",
            "media_type",
            "caption",
            "duration",
            "created_at",
            "expires_at",
            "view_count",
            "viewed_by_me",
            "my_reaction",
            "reaction_counts",
            "reaction_list",
            "is_owner",
            "is_active",
        ]
        read_only_fields = fields

    def _abs(self, url):
        if not url:
            return None
        if url.startswith(("http://", "https://")):
            return _ensure_media_https(url)
        request = self.context.get("request")
        if request:
            return _ensure_media_https(request.build_absolute_uri(url))
        return url

    def get_media_url(self, obj):
        return self._abs(obj.media.url) if obj.media else None

    def get_preview_url(self, obj):
        if obj.thumbnail:
            return self._abs(obj.thumbnail.url)
        return self.get_media_url(obj)

    def get_viewed_by_me(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        if user.id == obj.user_id:
            return True
        viewed_ids = self.context.get("viewed_story_ids")
        if viewed_ids is not None:
            return obj.id in viewed_ids
        return obj.view_records.filter(user=user).exists()

    def get_view_count(self, obj):
        """Only the story owner may see the aggregate view count."""
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user and user.is_authenticated and user.id == obj.user_id:
            return obj.view_count
        return None

    def get_my_reaction(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return None
        mine = self.context.get("my_reactions")
        if mine is not None:
            return mine.get(obj.id)
        row = obj.reactions.filter(user=user).first()
        return row.reaction_type if row else None

    def get_reaction_counts(self, obj):
        counts = {key: 0 for key, _ in STORY_REACTION_TYPES}
        for reaction in obj.reactions.all():
            if reaction.reaction_type in counts:
                counts[reaction.reaction_type] += 1
        return counts

    def get_reaction_list(self, obj):
        """Expose reactor identities only in the owner's story response."""
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated or user.id != obj.user_id:
            return []
        return [
            {
                "user": {
                    "id": reaction.user_id,
                    "username": reaction.user.username,
                    "first_name": reaction.user.first_name,
                },
                "reaction_type": reaction.reaction_type,
                "created_at": reaction.created_at,
            }
            for reaction in obj.reactions.all()
        ]

    def get_is_owner(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        return bool(user and user.is_authenticated and user.id == obj.user_id)

    def get_is_active(self, obj):
        return obj.is_active()


class SocialMediaSearchSerializer(serializers.Serializer):
    """
    Serializer to combine search results from multiple models (Users and Posts).
    """
    # Use your existing serializers to handle the detailed data structure
    users = UserSerializer(many=True, read_only=True)
    posts = PostSerializer(many=True, read_only=True)
    
    # Optional: include a count of results
    total_user_results = serializers.IntegerField(read_only=True)
    total_post_results = serializers.IntegerField(read_only=True)

class EditProfileSerializer(serializers.ModelSerializer):
    # Ensure profile_pics is handled correctly for file uploads
    profile_pics = serializers.ImageField(required=False, allow_null=True)
    
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'phone_number', 'profile_pics', 'about', 'state', 'country']
        
        extra_kwargs = {
            'username': {'required': False},
            'first_name': {'required': False},
            'last_name': {'required': False},
            'email': {'required': False, 'allow_blank': True},
            'phone_number': {'required': False},
            'about': {'required': False},
            'state': {'required': False},
            'country': {'required': False},
        }
        
    # FIX 1: Add the allow_blank=True to the email field explicitly to allow empty strings.
    # We rely on the model itself to enforce whether the field can truly be blank.
    # Since you didn't provide the model, we assume email can be blank/null.
    # If the model requires an email, this will not fully solve the issue, but it's the DRF fix.
    
    # FIX 2: Refined uniqueness check
    def validate_email(self, value):
        user = self.context['request'].user
        
        # 1. If the email field is sent as an empty string, don't run uniqueness check.
        #    (The field will default to the model's behavior: blank or not.)
        if not value:
            # If your User model requires email (null=False, blank=False), Django will throw a non-field error later.
            return value 
            
        # 2. Check if the email being validated is the same as the current user's email
        #    (This covers when the user sends their existing email without changing it)
        if self.instance and self.instance.email == value:
            return value 
            
        # 3. If the email is new, proceed with the uniqueness check
        if User.objects.exclude(pk=user.pk).filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email is already in use by another user.")
            
        return value

    # Keep the refined username validation logic from the previous fix:
    def validate_username(self, value):
        user = self.context['request'].user
        if self.instance and self.instance.username == value:
            return value
        if User.objects.exclude(pk=user.pk).filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_profile_pics(self, value):
        if not value:
            return value
        from network.utils.upload_validation import validate_uploaded_image

        err = validate_uploaded_image(value)
        if err:
            raise serializers.ValidationError(err)
        return value


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    city = serializers.CharField(required=False, allow_blank=True, max_length=100)
    state = serializers.CharField(required=False, allow_blank=True, max_length=100)
    country = serializers.CharField(required=False, allow_blank=True, max_length=100)
    # Legacy wallet fields from older app builds — accepted but ignored.
    wallet_middle_name = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=80
    )
    wallet_dob = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=10)
    wallet_city = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=100)
    wallet_address = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=255)
    wallet_terms_accepted = serializers.BooleanField(write_only=True, required=False, default=False)
    wallet_terms_version = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=32
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'password',
            'profile_pics',
            'city',
            'state',
            'country',
            'wallet_middle_name',
            'wallet_dob',
            'wallet_city',
            'wallet_address',
            'wallet_terms_accepted',
            'wallet_terms_version',
        ]

    def validate_phone_number(self, value):
        import re

        s = re.sub(r"\s+", " ", (value or "").strip())
        if not s:
            return ""
        if not re.match(r"^[\d+\s().-]+$", s):
            raise serializers.ValidationError(
                "Phone number can only contain digits, +, spaces, hyphens, and parentheses."
            )
        digits = re.sub(r"\D", "", s)
        if len(digits) < 7 or len(digits) > 15:
            raise serializers.ValidationError(
                "Enter a valid phone number (7–15 digits)."
            )
        if len(s) > 20:
            raise serializers.ValidationError("Phone number is too long.")
        return s

    def validate(self, attrs):
        username = (attrs.get("username") or "").strip()
        email = (attrs.get("email") or "").strip()
        if username and User.objects.filter(username__iexact=username).exists():
            raise serializers.ValidationError(
                {"username": "This username is already taken."}
            )
        if email and User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                {"email": "An account with this email already exists."}
            )
        return attrs

    def create(self, validated_data):
        legacy_city = (validated_data.pop("wallet_city", None) or "").strip()
        validated_data.pop("wallet_middle_name", None)
        validated_data.pop("wallet_dob", None)
        validated_data.pop("wallet_address", None)
        validated_data.pop("wallet_terms_accepted", None)
        validated_data.pop("wallet_terms_version", None)

        def _loc(value):
            s = (value or "").strip()
            return s[:100] if s else None

        city = _loc(validated_data.pop("city", None)) or _loc(legacy_city)
        state = _loc(validated_data.pop("state", None))
        country = _loc(validated_data.pop("country", None)) or "Nigeria"

        user = User.objects.create_user(**validated_data)
        User.objects.filter(pk=user.pk).update(
            is_active=False,
            city=city,
            state=state,
            country=country,
        )
        user.refresh_from_db()
        return user
        
#MARKETPLACE SERIALIZERS


class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = ['id', 'currencyName']

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'categoryName']

class MarketImageSerializer(serializers.ModelSerializer):
    """Serializer for a single product image."""
    class Meta:
        model = MarketImage
        fields = ['image']


class ProductSerializer(serializers.ModelSerializer):
    # Field for displaying images in a GET request (read-only)
    images = MarketImageSerializer(many=True, read_only=True)
    
    # Fields for displaying related objects (read-only)
    seller = serializers.CharField(source='seller.username', read_only=True)
    seller_id = serializers.IntegerField(source='seller.id', read_only=True)
    seller_profile_pics = serializers.ImageField(source='seller.profile_pics', read_only=True)
    seller_first_name = serializers.CharField(source='seller.first_name', read_only=True)
    seller_last_name = serializers.CharField(source='seller.last_name', read_only=True)
    
    # THE FIX: Add explicit output serializers for currency and category.
    # These fields will be used for GET requests, embedding the full object.
    currency = CurrencySerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    
    # The writable fields for POST/PUT requests
    currency_id = serializers.PrimaryKeyRelatedField(
        queryset=Currency.objects.all(), source='currency', write_only=True
    )
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category', write_only=True
    )
    
    # The field for is_active
    is_active = serializers.BooleanField(default=True)
    state_display = serializers.CharField(source='get_state_display', read_only=True)
    
    # Product rating fields
    average_rating = serializers.DecimalField(max_digits=3, decimal_places=2, read_only=True)
    total_reviews = serializers.IntegerField(read_only=True)
    is_suqsphere_shirt = serializers.SerializerMethodField()

    def get_is_suqsphere_shirt(self, obj):
        from network.suqsphere_shirt import is_suqsphere_shirt_product

        return is_suqsphere_shirt_product(obj)

    def _viewer_may_see_address(self, user, product):
        if not user or not getattr(user, "is_authenticated", False):
            return False
        if getattr(user, "is_staff", False) or product.seller_id == user.id:
            return True
        from network.utils.purchase_verification import user_may_review_product

        return user_may_review_product(user, product)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        user = getattr(request, "user", None) if request else None
        if not self._viewer_may_see_address(user, instance):
            for field in ("country", "city", "address_line1", "address_line2", "postal_code"):
                data.pop(field, None)
        return data

    class Meta:
        model = Product
        fields = [
            'id', 'title', 'description', 'price', 'stock_quantity', 'is_active', 
            'is_featured', 'is_sold_out', 'poor', 'seller', 'seller_id', 'seller_profile_pics', 
            'seller_first_name', 'seller_last_name', 'images', 'state_display',
            'currency', 'state', 'category', # Now correctly represented for output
            'currency_id', 'category_id', # Writable fields for input
            'created_at', 'updated_at', 'weight',
            'average_rating', 'total_reviews', # Product rating fields
            'is_suqsphere_shirt',
            # Address fields for Terminal Africa
            'country', 'city', 'address_line1', 'address_line2', 'postal_code',
        ]
        extra_kwargs = {
            'state': {'required': True},
            'country': {'required': False},  # Has default value
            'city': {'required': False},  # Has default value
            'address_line1': {'required': False},  # Has default value
            'address_line2': {'required': False},
            'postal_code': {'required': False},
        }

    def create(self, validated_data):
        images_data = self.context.get('request').FILES.getlist('images')
        from network.utils.upload_validation import validate_uploaded_images
        from rest_framework.exceptions import ValidationError

        img_err = validate_uploaded_images(images_data)
        if img_err:
            raise ValidationError({"images": img_err})

        # Extract address fields from validated_data to ensure they're saved
        # Use get() to provide defaults if fields aren't provided
        country = validated_data.pop('country', None) or 'Nigeria'
        city = validated_data.pop('city', None) or 'Ikeja'
        address_line1 = validated_data.pop('address_line1', None) or '1, Denro Estate'
        address_line2 = validated_data.pop('address_line2', None) or ''
        postal_code = validated_data.pop('postal_code', None) or ''
        
        # Create product with all fields including address fields
        product = Product.objects.create(
            seller=self.context['request'].user,
            country=country,
            city=city,
            address_line1=address_line1,
            address_line2=address_line2 if address_line2 else None,
            postal_code=postal_code if postal_code else None,
            **validated_data  # This includes all other fields
        )

        for image_file in images_data:
            MarketImage.objects.create(product=product, image=image_file)

        return product

class MarketCommentSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField()

    class Meta:
        model = MarketComment
        fields = ['id', 'author', 'message', 'created_at']

    def validate_message(self, value):
        from network.utils.content_filter import validate_user_text
        from network.utils.html_sanitize import sanitize_user_text

        err = validate_user_text(value or "")
        if err:
            raise serializers.ValidationError(err.get("detail", "Invalid content"))
        return sanitize_user_text(value or "", max_length=5000)

class CartItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    
    class Meta:
        model = CartItem
        fields = ['id', 'product', 'quantity', 'shirt_size', 'shirt_color']

class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    groups = serializers.SerializerMethodField()
    grand_total = serializers.SerializerMethodField()
    items_subtotal = serializers.SerializerMethodField()
    buyer_state = serializers.SerializerMethodField()
    buyer_state_display = serializers.SerializerMethodField()
    profile_state_required = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = [
            'id',
            'user',
            'items',
            'groups',
            'grand_total',
            'items_subtotal',
            'buyer_state',
            'buyer_state_display',
            'profile_state_required',
            'created_at',
        ]

    def _pricing(self, obj):
        if not hasattr(self, '_cached_cart_pricing'):
            from network.cart_utils import compute_cart_pricing

            request = self.context.get('request')
            user = request.user if request and request.user.is_authenticated else None
            items = list(
                obj.items.select_related(
                    'product', 'product__currency', 'product__seller'
                ).all()
            )
            self._cached_cart_pricing = compute_cart_pricing(user, items)
        return self._cached_cart_pricing

    def get_groups(self, obj):
        pricing = self._pricing(obj)
        out = []
        for g in pricing['groups']:
            out.append(
                {
                    'state': g['state_label'],
                    'state_code': g['state_code'],
                    'items': CartItemSerializer(g['items'], many=True).data,
                    'subtotal': str(g['subtotal']),
                    'delivery_fee': str(g['delivery_fee']),
                    'order_total': str(g['order_total']),
                    'is_interstate': g['is_interstate'],
                    'warning': g['warning'],
                }
            )
        return out

    def get_grand_total(self, obj):
        return str(self._pricing(obj)['grand_total'])

    def get_items_subtotal(self, obj):
        return str(self._pricing(obj)['items_subtotal'])

    def get_buyer_state(self, obj):
        u = getattr(self.context.get('request'), 'user', None)
        return getattr(u, 'state', None) or None

    def get_buyer_state_display(self, obj):
        u = getattr(self.context.get('request'), 'user', None)
        if not u or not getattr(u, 'state', None):
            return None
        return u.get_state_display() if hasattr(u, 'get_state_display') else u.state

    def get_profile_state_required(self, obj):
        u = getattr(self.context.get('request'), 'user', None)
        if not u:
            return True
        country = (getattr(u, 'country', None) or 'Nigeria').lower()
        if country != 'nigeria':
            return False
        return not bool(getattr(u, 'state', None))

class OrderItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    seller_id = serializers.IntegerField(source='seller.id', read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'quantity', 'price_at_purchase', 'seller_id', 'shirt_size', 'shirt_color']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    buyer = serializers.StringRelatedField()

    class Meta:
        model = Order
        fields = [
            'id',
            'buyer',
            'total_amount',
            'order_currency',
            'state',
            'shipping_cost',
            'status',
            'transaction_id',
            'items',
            'created_at',
            'updated_at',
            
        ]

class CompletedPurchaseSerializer(serializers.ModelSerializer):
    buyer = serializers.StringRelatedField()
    seller = serializers.StringRelatedField()
    product = ProductSerializer(read_only=True)

    class Meta:
        model = CompletedPurchase
        fields = [
            'id',
            'buyer',
            'seller',
            'product',
            'quantity',
            'total_price',
            'payment_method',
            'status',
            'created_at',
        ]
# serializers.py
class ReviewSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'product', 'author', 'rating', 'comment', 'created_at']
        read_only_fields = ['product', 'author']

    def validate_comment(self, value):
        from network.utils.content_filter import validate_user_text
        from network.utils.html_sanitize import sanitize_user_text

        err = validate_user_text(value or "")
        if err:
            raise serializers.ValidationError(err.get("detail", "Invalid content"))
        return sanitize_user_text(value or "", max_length=500)

class NotificationSerializer(serializers.ModelSerializer):
    sender_username = serializers.SerializerMethodField()
    sender_profile_pic_url = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            'id', 'recipient', 'sender', 'sender_username', 'sender_profile_pic_url',
            'notification_type', 'message', 'url', 'metadata', 'is_read', 'created_at',
        ]

    def get_sender_username(self, obj):
        return obj.sender.username if obj.sender else None

    def get_sender_profile_pic_url(self, obj):
        from django.conf import settings
        if not obj.sender:
            return None
        if obj.sender.profile_pics:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.sender.profile_pics.url)
            base = getattr(settings, 'FRONTEND_URL', '') or ''
            url = obj.sender.profile_pics.url
            return (base.rstrip('/') + (url if url.startswith('/') else '/' + url)) if url else None
        return getattr(settings, 'DEFAULT_AVATAR_URL', None)  

class FeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = ['id', 'prompt', 'response', 'user_feedback', 'created_at']
        read_only_fields = ['id', 'created_at']


# ============================================================================
# SERVICES MARKETPLACE SERIALIZERS
# ============================================================================

class ServiceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory
        fields = ['id', 'name', 'description', 'icon', 'created_at']


class ArtisanSkillBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArtisanSkill
        fields = ['id', 'name', 'slug', 'icon', 'description']


class GigSerializer(serializers.ModelSerializer):
    client = UserSerializer(read_only=True)
    selected_freelancer = UserSerializer(read_only=True)
    category = ServiceCategorySerializer(read_only=True)
    currency = CurrencySerializer(read_only=True)
    artisan_skill = ArtisanSkillBriefSerializer(read_only=True)
    applications_count = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    hire_status = serializers.SerializerMethodField()
    funding_tx_ref = serializers.CharField(source="flutterwave_payment_ref", read_only=True)
    funding_transaction_id = serializers.CharField(source="flutterwave_transaction_id", read_only=True)

    def get_hire_status(self, obj):
        if obj.status == 'cancelled':
            return 'cancelled'
        if obj.status == 'completed_pending_admin':
            return 'pending_payout'
        if obj.status == 'completed':
            return 'completed'
        if obj.status == 'in_progress':
            return 'in_progress'
        if obj.is_direct_booking and obj.is_funded and obj.status == 'open':
            return 'confirmed'
        if obj.accepted_quote_id and not obj.is_funded:
            return 'awaiting_payment'
        if obj.is_direct_booking and obj.artisan_quotes.filter(status='pending').exists():
            return 'quoted'
        return 'requested'

    def get_status_display(self, obj):
        """Custom status display for hire lifecycle."""
        if obj.status == 'completed_pending_admin':
            return 'Awaiting platform payout'
        return obj.get_status_display()

    class Meta:
        model = Gig
        fields = [
            'id', 'listing_type', 'title', 'description', 'category', 'required_skills',
            'client', 'budget', 'currency', 'deadline', 'status', 'status_display',
            'selected_freelancer', 'escrow_amount', 'escrow_status',
            'is_funded', 'funded_at', 'funding_tx_ref', 'funding_transaction_id', 'funded_amount',
            'is_direct_booking', 'artisan_skill', 'location_state', 'location_city',
            'location_area', 'location_address', 'scheduled_date', 'scheduled_time',
            'accepted_quote', 'agreed_price',
            'hire_status', 'applications_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['client', 'created_at', 'updated_at']

    def get_applications_count(self, obj):
        return obj.applications.count()


class GigPublicSerializer(serializers.ModelSerializer):
    """Marketplace listing without financial / payment identifiers."""

    client = UserSerializer(read_only=True)
    category = ServiceCategorySerializer(read_only=True)
    currency = CurrencySerializer(read_only=True)
    applications_count = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = Gig
        fields = [
            "id",
            "listing_type",
            "title",
            "description",
            "category",
            "required_skills",
            "client",
            "budget",
            "currency",
            "deadline",
            "status",
            "status_display",
            "applications_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_status_display(self, obj):
        if obj.status == "completed_pending_admin":
            return "Completed"
        return obj.get_status_display()

    def get_applications_count(self, obj):
        return obj.applications.count()


class GigCreateSerializer(serializers.ModelSerializer):
    listing_type = serializers.ChoiceField(
        choices=[('hire', 'hire'), ('offer', 'offer')],
        default='hire',
        required=False,
    )

    class Meta:
        model = Gig
        fields = [
            'listing_type', 'title', 'description', 'category', 'required_skills',
            'budget', 'currency', 'deadline'
        ]

    def create(self, validated_data):
        validated_data['client'] = self.context['request'].user
        validated_data.setdefault('listing_type', 'hire')
        return super().create(validated_data)


class GigApplicationSerializer(serializers.ModelSerializer):
    freelancer = UserSerializer(read_only=True)
    gig = GigSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    cv_url = serializers.SerializerMethodField()
    
    class Meta:
        model = GigApplication
        fields = [
            'id', 'gig', 'freelancer', 'proposal_message', 'proposed_price',
            'estimated_delivery_time', 'status', 'status_display',
            'cv', 'cv_url', 'is_completed', 'completed_at',
            'policy_accepted', 'policy_accepted_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['freelancer', 'status', 'is_completed', 'completed_at', 'created_at', 'updated_at']
    
    def get_cv_url(self, obj):
        if obj.cv:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.cv.url)
        return None
    
    def create(self, validated_data):
        validated_data['freelancer'] = self.context['request'].user
        if validated_data.get('policy_accepted'):
            validated_data['policy_accepted_at'] = timezone.now()
        return super().create(validated_data)


class GigApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GigApplication
        fields = [
            'gig', 'proposal_message', 'proposed_price',
            'estimated_delivery_time', 'policy_accepted', 'cv'
        ]
    
    def validate_cv(self, value):
        """Validate CV file type and size"""
        if value:
            # Check file extension
            allowed_extensions = ['.pdf', '.doc', '.docx']
            file_extension = value.name.lower().split('.')[-1] if '.' in value.name else ''
            if file_extension not in [ext.replace('.', '') for ext in allowed_extensions]:
                raise serializers.ValidationError(
                    'CV must be a PDF, DOC, or DOCX file.'
                )
            
            # Check file size (max 10MB)
            max_size = 10 * 1024 * 1024  # 10MB
            if value.size > max_size:
                raise serializers.ValidationError(
                    'CV file size must be less than 10MB.'
                )
        return value
    
    def validate(self, data):
        if not data.get('policy_accepted'):
            raise serializers.ValidationError({
                'policy_accepted': 'You must accept the platform policy to apply for gigs.'
            })
        return data
    
    def create(self, validated_data):
        validated_data['freelancer'] = self.context['request'].user
        validated_data['policy_accepted_at'] = timezone.now()
        return super().create(validated_data)


# ============================================================================
# JOB BOARD SERIALIZERS
# ============================================================================

class JobCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = JobCategory
        fields = ['id', 'name', 'description', 'created_at']


class JobListingSerializer(serializers.ModelSerializer):
    employer = UserSerializer(read_only=True)
    category = JobCategorySerializer(read_only=True)
    salary_currency = CurrencySerializer(read_only=True)
    job_type_display = serializers.CharField(source='get_job_type_display', read_only=True)
    salary_type_display = serializers.CharField(source='get_salary_type_display', read_only=True)
    applications_count = serializers.SerializerMethodField()
    
    class Meta:
        model = JobListing
        fields = [
            'id', 'job_title', 'company_name', 'job_type', 'job_type_display',
            'location', 'category', 'description', 'requirements',
            'salary_min', 'salary_max', 'salary_currency', 'salary_type', 'salary_type_display',
            'employer', 'is_active', 'is_closed', 'closed_at',
            'applications_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['employer', 'created_at', 'updated_at', 'closed_at']
    
    def get_applications_count(self, obj):
        return obj.applications.count()


class JobListingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobListing
        fields = [
            'job_title', 'company_name', 'job_type', 'location', 'category',
            'description', 'requirements', 'salary_min', 'salary_max',
            'salary_currency', 'salary_type'
        ]
    
    def create(self, validated_data):
        validated_data['employer'] = self.context['request'].user
        return super().create(validated_data)


class JobApplicationSerializer(serializers.ModelSerializer):
    applicant = UserSerializer(read_only=True)
    job = JobListingSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    resume_url = serializers.SerializerMethodField()
    
    class Meta:
        model = JobApplication
        fields = [
            'id', 'job', 'applicant', 'cover_letter', 'resume', 'resume_url',
            'use_profile_as_resume', 'status', 'status_display',
            'policy_accepted', 'policy_accepted_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['applicant', 'status', 'created_at', 'updated_at']
    
    def get_resume_url(self, obj):
        if obj.resume:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.resume.url)
        return None


class JobApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplication
        fields = [
            'job', 'cover_letter', 'resume', 'use_profile_as_resume', 'policy_accepted'
        ]
    
    def validate(self, data):
        if not data.get('policy_accepted'):
            raise serializers.ValidationError({
                'policy_accepted': 'You must accept the platform policy to apply for jobs.'
            })
        if not data.get('resume') and not data.get('use_profile_as_resume'):
            raise serializers.ValidationError({
                'resume': 'You must either upload a resume or use your profile as resume.'
            })
        return data
    
    def create(self, validated_data):
        validated_data['applicant'] = self.context['request'].user
        validated_data['policy_accepted_at'] = timezone.now()
        return super().create(validated_data)


# ============================================================================
# SERVICE PROFILE SERIALIZERS
# ============================================================================

class ServiceSkillSerializer(serializers.ModelSerializer):
    proficiency_level_display = serializers.CharField(source='get_proficiency_level_display', read_only=True)
    
    class Meta:
        model = ServiceSkill
        fields = [
            'id', 'skill_name', 'proficiency_level', 'proficiency_level_display',
            'years_of_experience', 'created_at'
        ]
        read_only_fields = ['created_at']


class ServicePortfolioImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = ServicePortfolioImage
        fields = ['id', 'image', 'image_url', 'caption', 'order']
    
    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
        return None


class ServicePortfolioSerializer(serializers.ModelSerializer):
    images = ServicePortfolioImageSerializer(many=True, read_only=True)
    related_gig_title = serializers.CharField(source='related_gig.title', read_only=True)
    related_job_title = serializers.CharField(source='related_job.job_title', read_only=True)
    
    class Meta:
        model = ServicePortfolio
        fields = [
            'id', 'title', 'description', 'project_url',
            'related_gig', 'related_gig_title', 'related_job', 'related_job_title',
            'images', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class ServiceReviewSerializer(serializers.ModelSerializer):
    reviewer = UserSerializer(read_only=True)
    reviewed_user = UserSerializer(read_only=True)
    related_gig_title = serializers.CharField(source='related_gig.title', read_only=True)
    related_job_title = serializers.CharField(source='related_job.job_title', read_only=True)
    
    class Meta:
        model = ServiceReview
        fields = [
            'id', 'reviewer', 'reviewed_user', 'rating', 'comment',
            'related_gig', 'related_gig_title', 'related_job', 'related_job_title',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['reviewer', 'created_at', 'updated_at']


class ServiceReviewCreateSerializer(serializers.ModelSerializer):
    gig = serializers.IntegerField(source='related_gig_id', required=False, allow_null=True)
    
    class Meta:
        model = ServiceReview
        fields = [
            'reviewed_user', 'rating', 'comment', 'gig', 'related_gig', 'related_job'
        ]
        extra_kwargs = {
            'related_gig': {'required': False},
            'related_job': {'required': False},
        }
    
    def validate(self, data):
        # Ensure user is reviewing someone else
        request = self.context.get('request')
        if request and data.get('reviewed_user') == request.user:
            raise serializers.ValidationError({
                'reviewed_user': 'You cannot review yourself.'
            })
        return data

    def validate_comment(self, value):
        from network.utils.content_filter import validate_user_text
        from network.utils.html_sanitize import sanitize_user_text

        err = validate_user_text(value or '')
        if err:
            raise serializers.ValidationError(err.get('detail', 'Invalid content'))
        return sanitize_user_text(value or '', max_length=5000)
    
    def create(self, validated_data):
        validated_data['reviewer'] = self.context['request'].user
        return super().create(validated_data)


class ServiceProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    hourly_rate_currency = CurrencySerializer(read_only=True)
    availability_display = serializers.CharField(source='get_availability_display', read_only=True)
    skills = ServiceSkillSerializer(source='user.service_skills', many=True, read_only=True)
    portfolio = ServicePortfolioSerializer(source='user.service_portfolio', many=True, read_only=True)
    reviews = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    total_reviews = serializers.SerializerMethodField()
    
    class Meta:
        model = ServiceProfile
        fields = [
            'id', 'user', 'bio', 'hourly_rate', 'hourly_rate_currency',
            'availability', 'availability_display', 'completed_jobs_count',
            'skills', 'portfolio', 'reviews', 'average_rating', 'total_reviews',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['completed_jobs_count', 'created_at', 'updated_at']
    
    def get_reviews(self, obj):
        """Get reviews for the user associated with this profile"""
        reviews = obj.user.service_reviews.all().order_by('-created_at')
        return ServiceReviewSerializer(reviews, many=True, context=self.context).data
    
    def get_average_rating(self, obj):
        """Calculate average rating from user's reviews (Google-style calculation)"""
        from django.db.models import Avg
        avg_rating = obj.user.service_reviews.aggregate(avg_rating=Avg('rating'))['avg_rating']
        return round(avg_rating, 2) if avg_rating else 0.0
    
    def get_total_reviews(self, obj):
        """Get total number of reviews for the user"""
        return obj.user.service_reviews.count()


class ServiceProfileCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceProfile
        fields = [
            'bio', 'hourly_rate', 'hourly_rate_currency', 'availability'
        ]
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


# ============================================================================
# POLICY AND SAFETY SERIALIZERS
# ============================================================================

class PlatformPolicyAcceptanceSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    policy_type_display = serializers.CharField(source='get_policy_type_display', read_only=True)
    
    class Meta:
        model = PlatformPolicyAcceptance
        fields = [
            'id', 'user', 'policy_type', 'policy_type_display',
            'related_gig', 'related_job', 'accepted_at',
            'ip_address', 'user_agent', 'warning_message_shown'
        ]
        read_only_fields = ['user', 'accepted_at']


class FraudReportSerializer(serializers.ModelSerializer):
    reporter = UserSerializer(read_only=True)
    reported_user = UserSerializer(read_only=True)
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = FraudReport
        fields = [
            'id', 'reporter', 'reported_user', 'related_gig', 'related_job',
            'report_type', 'report_type_display', 'description', 'evidence',
            'status', 'status_display', 'admin_notes',
            'created_at', 'updated_at', 'resolved_at'
        ]
        read_only_fields = ['reporter', 'status', 'created_at', 'updated_at', 'resolved_at', 'admin_notes']
    
    def create(self, validated_data):
        validated_data['reporter'] = self.context['request'].user
        return super().create(validated_data)


class FraudReportCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FraudReport
        fields = [
            'reported_user', 'related_gig', 'related_job',
            'report_type', 'description', 'evidence'
        ]
    
    def validate(self, data):
        if not data.get('reported_user') and not data.get('related_gig') and not data.get('related_job'):
            raise serializers.ValidationError(
                'You must specify either a reported user, related gig, or related job.'
            )
        return data


# ============================================================================
# CROWDFUNDING SERIALIZERS
# ============================================================================

class CampaignCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignCategory
        fields = ['id', 'name', 'description', 'icon', 'created_at']
        read_only_fields = ['created_at']


class CampaignEvidenceSerializer(serializers.ModelSerializer):
    evidence_type_display = serializers.CharField(source='get_evidence_type_display', read_only=True)
    
    class Meta:
        model = CampaignEvidence
        fields = [
            'id', 'evidence_type', 'evidence_type_display', 'file', 
            'link_url', 'link_description', 'description', 'uploaded_at'
        ]
        read_only_fields = ['uploaded_at']


class CampaignUpdateImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignUpdateImage
        fields = ['id', 'image', 'uploaded_at']
        read_only_fields = ['uploaded_at']


class CampaignUpdateSerializer(serializers.ModelSerializer):
    posted_by = UserSerializer(read_only=True)
    images = CampaignUpdateImageSerializer(many=True, read_only=True)
    
    class Meta:
        model = CampaignUpdate
        fields = ['id', 'campaign', 'posted_by', 'title', 'content', 'images', 'created_at', 'updated_at']
        read_only_fields = ['posted_by', 'created_at', 'updated_at']


class CampaignCommentSerializer(serializers.ModelSerializer):
    commenter = UserSerializer(read_only=True)
    commenter_display_name = serializers.SerializerMethodField()
    
    class Meta:
        model = CampaignComment
        fields = ['id', 'campaign', 'commenter', 'commenter_display_name', 'content', 'is_anonymous', 'created_at', 'updated_at']
        read_only_fields = ['commenter', 'created_at', 'updated_at']
    
    def get_commenter_display_name(self, obj):
        return "Anonymous" if obj.is_anonymous else obj.commenter.username


class CampaignSerializer(serializers.ModelSerializer):
    """Serializer for reading campaign data"""
    creator = UserSerializer(read_only=True)
    category = CampaignCategorySerializer(read_only=True)
    currency = serializers.StringRelatedField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    evidence = CampaignEvidenceSerializer(many=True, read_only=True)
    total_raised = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    progress_percentage = serializers.FloatField(read_only=True)
    donor_count = serializers.IntegerField(read_only=True)
    can_receive_donations = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'title', 'description', 'category', 'creator',
            'target_amount', 'currency', 'end_date',
            'status', 'status_display', 'is_verified',
            'approved_by', 'approved_at', 'admin_approval_notes',
            'evidence', 'total_raised', 'progress_percentage', 
            'donor_count', 'can_receive_donations',
            'fraud_score', 'is_flagged',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'status', 'is_verified', 'approved_by', 'approved_at',
            'admin_approval_notes', 'total_raised', 'progress_percentage',
            'donor_count', 'can_receive_donations', 'fraud_score',
            'is_flagged', 'created_at', 'updated_at'
        ]


class CampaignCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating campaigns"""
    class Meta:
        model = Campaign
        fields = [
            'title', 'description', 'category', 'target_amount',
            'currency', 'end_date'
        ]
    
    def create(self, validated_data):
        validated_data['creator'] = self.context['request'].user
        validated_data['status'] = 'draft'  # Start as draft
        return super().create(validated_data)


class DonationSerializer(serializers.ModelSerializer):
    """Serializer for reading donation data"""
    donor = UserSerializer(read_only=True)
    donor_display_name = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Donation
        fields = [
            'id', 'campaign', 'donor', 'donor_display_name', 'amount',
            'is_anonymous', 'status', 'status_display', 'message',
            'consent_accepted', 'consent_accepted_at',
            'created_at', 'confirmed_at'
        ]
        read_only_fields = [
            'donor', 'status', 'consent_accepted_at', 'created_at', 'confirmed_at'
        ]
    
    def get_donor_display_name(self, obj):
        return "Anonymous" if obj.is_anonymous else obj.donor.username


class DonationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating donations"""
    class Meta:
        model = Donation
        fields = [
            'campaign', 'amount', 'is_anonymous', 'message', 'consent_accepted'
        ]
    
    def validate(self, data):
        campaign = data.get('campaign')
        if campaign and not campaign.can_receive_donations():
            raise serializers.ValidationError(
                'This campaign cannot receive donations at this time.'
            )
        if not data.get('consent_accepted'):
            raise serializers.ValidationError(
                'You must accept the donation consent before proceeding.'
            )
        return data
    
    def create(self, validated_data):
        validated_data['donor'] = self.context['request'].user
        validated_data['consent_accepted_at'] = timezone.now()
        # Generate unique transaction reference
        import uuid
        validated_data['flutterwave_tx_ref'] = f"SQ_{uuid.uuid4().hex[:16]}"
        validated_data['status'] = 'pending'
        return super().create(validated_data)


class WithdrawalRequestSerializer(serializers.ModelSerializer):
    """Serializer for reading withdrawal requests"""
    requested_by = UserSerializer(read_only=True)
    campaign = CampaignSerializer(read_only=True)
    currency = serializers.StringRelatedField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    reviewed_by = UserSerializer(read_only=True)
    
    class Meta:
        model = WithdrawalRequest
        fields = [
            'id', 'campaign', 'requested_by', 'amount', 'currency',
            'reason', 'bank_account_details', 'status', 'status_display',
            'reviewed_by', 'reviewed_at', 'admin_notes', 'rejection_reason',
            'processed_at', 'transaction_reference',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'requested_by', 'status', 'reviewed_by', 'reviewed_at',
            'admin_notes', 'rejection_reason', 'processed_at',
            'transaction_reference', 'created_at', 'updated_at'
        ]


class WithdrawalRequestCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating withdrawal requests"""
    class Meta:
        model = WithdrawalRequest
        fields = ['campaign', 'amount', 'currency', 'reason', 'bank_account_details']
    
    def validate(self, data):
        campaign = data.get('campaign')
        user = self.context['request'].user
        
        if campaign and campaign.creator != user:
            raise serializers.ValidationError(
                'You can only request withdrawals for your own campaigns.'
            )
        
        if campaign and campaign.status in ['suspended', 'rejected', 'draft']:
            raise serializers.ValidationError(
                'You cannot request withdrawals for campaigns in this status.'
            )
        
        # Check available balance
        if campaign:
            escrow = campaign.escrow_balance
            if escrow:
                escrow.update_balance()
                if data.get('amount') > escrow.available_balance:
                    raise serializers.ValidationError(
                        f'Amount exceeds available balance of {escrow.available_balance}'
                    )
                if escrow.is_frozen:
                    raise serializers.ValidationError(
                        'Funds are frozen and cannot be withdrawn.'
                    )
        
        return data
    
    def create(self, validated_data):
        validated_data['requested_by'] = self.context['request'].user
        validated_data['status'] = 'pending'
        return super().create(validated_data)


class CampaignReportSerializer(serializers.ModelSerializer):
    """Serializer for reading campaign reports"""
    reporter = UserSerializer(read_only=True)
    campaign = CampaignSerializer(read_only=True)
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = CampaignReport
        fields = [
            'id', 'campaign', 'reporter', 'report_type', 'report_type_display',
            'description', 'status', 'status_display', 'admin_notes',
            'resolved_by', 'resolved_at', 'created_at'
        ]
        read_only_fields = [
            'reporter', 'status', 'admin_notes', 'resolved_by',
            'resolved_at', 'created_at'
        ]


class CampaignReportCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating campaign reports"""
    class Meta:
        model = CampaignReport
        fields = ['campaign', 'report_type', 'description']
    
    def create(self, validated_data):
        validated_data['reporter'] = self.context['request'].user
        validated_data['status'] = 'pending'
        return super().create(validated_data)


class CampaignAdminActionSerializer(serializers.ModelSerializer):
    """Serializer for admin actions audit trail"""
    admin = UserSerializer(read_only=True)
    campaign = CampaignSerializer(read_only=True)
    action_type_display = serializers.CharField(source='get_action_type_display', read_only=True)
    
    class Meta:
        model = CampaignAdminAction
        fields = [
            'id', 'campaign', 'admin', 'action_type', 'action_type_display',
            'notes', 'metadata', 'created_at'
        ]
        read_only_fields = ['admin', 'created_at']


class CampaignEscrowSerializer(serializers.ModelSerializer):
    """Serializer for campaign escrow balance"""
    campaign = CampaignSerializer(read_only=True)
    
    class Meta:
        model = CampaignEscrow
        fields = [
            'id', 'campaign', 'total_donations', 'total_withdrawn',
            'available_balance', 'is_frozen', 'frozen_at', 'frozen_by',
            'freeze_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'total_donations', 'total_withdrawn', 'available_balance',
            'frozen_at', 'frozen_by', 'created_at', 'updated_at'
        ]


# ============================================================================
# ESCROW SERIALIZERS
# ============================================================================

class EscrowTransactionSerializer(serializers.ModelSerializer):
    gig = GigSerializer(read_only=True)
    client = UserSerializer(read_only=True)
    freelancer = UserSerializer(read_only=True)
    currency = CurrencySerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_tx_ref = serializers.CharField(source='flutterwave_tx_ref', read_only=True)
    payment_transaction_id = serializers.CharField(source='flutterwave_transaction_id', read_only=True)

    class Meta:
        model = EscrowTransaction
        fields = [
            'id', 'gig', 'client', 'freelancer', 'amount', 'currency',
            'payment_tx_ref', 'payment_transaction_id',
            'status', 'status_display', 'released_at', 'refunded_at',
            'release_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at', 'released_at', 'refunded_at']


# ============================================================================
# ARTISANS SERIALIZERS
# ============================================================================

class ArtisanSkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArtisanSkill
        fields = ['id', 'name', 'slug', 'description', 'icon', 'created_at']


class ArtisanCustomSkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArtisanCustomSkill
        fields = ['id', 'name', 'status', 'created_at']


class ArtisanListItemSerializer(serializers.ModelSerializer):
    """Public artisan card for directory browse."""
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    name = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    skills = ArtisanSkillSerializer(many=True, read_only=True)
    custom_skills = serializers.SerializerMethodField()
    primary_skill = serializers.SerializerMethodField()
    skill_label = serializers.SerializerMethodField()
    portfolio_preview = serializers.SerializerMethodField()

    class Meta:
        model = ArtisanProfile
        fields = [
            'id', 'user_id', 'name', 'avatar', 'country', 'state', 'city',
            'skills_description', 'skills', 'custom_skills', 'primary_skill', 'skill_label',
            'is_active', 'portfolio_preview', 'updated_at',
        ]

    def get_custom_skills(self, obj):
        rows = obj.custom_skills.exclude(status=ArtisanCustomSkill.STATUS_REJECTED)
        return [{'id': row.id, 'name': row.name, 'status': row.status} for row in rows]

    def get_name(self, obj):
        u = obj.user
        full = f"{u.first_name or ''} {u.last_name or ''}".strip()
        return full or u.username

    def get_avatar(self, obj):
        request = self.context.get('request')
        if obj.user.profile_pics:
            if request:
                return request.build_absolute_uri(obj.user.profile_pics.url)
            return obj.user.profile_pics.url
        return None

    def get_primary_skill(self, obj):
        skill = obj.skills.first()
        return ArtisanSkillSerializer(skill).data if skill else None

    def get_skill_label(self, obj):
        from network.artisan_skill_utils import artisan_public_skill_label

        label = artisan_public_skill_label(obj)
        return label or None

    def get_portfolio_preview(self, obj):
        photos = obj.work_photos.all()[:3]
        request = self.context.get('request')
        out = []
        for p in photos:
            url = None
            if p.image:
                url = request.build_absolute_uri(p.image.url) if request else p.image.url
            out.append({'id': p.id, 'image_url': url})
        return out


class ExpertListSerializer(serializers.ModelSerializer):
    """Public expert card for 1448 Hire directory."""
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    name = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    bio = serializers.SerializerMethodField()
    skills = ArtisanSkillBriefSerializer(many=True, read_only=True)
    custom_skills = serializers.SerializerMethodField()
    primary_skill = serializers.SerializerMethodField()
    skill_label = serializers.SerializerMethodField()
    hourly_rate = serializers.SerializerMethodField()
    availability = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    completed_jobs = serializers.SerializerMethodField()
    is_verified = serializers.SerializerMethodField()
    portfolio_preview = serializers.SerializerMethodField()
    latitude = serializers.SerializerMethodField()
    longitude = serializers.SerializerMethodField()
    distance_km = serializers.SerializerMethodField()

    class Meta:
        model = ArtisanProfile
        fields = [
            'id', 'user_id', 'name', 'avatar', 'bio', 'country', 'state', 'city',
            'latitude', 'longitude', 'distance_km',
            'phone', 'email', 'skills', 'custom_skills', 'primary_skill', 'skill_label',
            'hourly_rate', 'availability',
            'rating', 'review_count', 'completed_jobs', 'is_verified', 'is_active',
            'portfolio_preview', 'skills_description', 'created_at',
        ]

    def _service_profile(self, obj):
        cache = getattr(self, '_sp_cache', None)
        if cache is None:
            self._sp_cache = {}
        if obj.user_id not in self._sp_cache:
            try:
                self._sp_cache[obj.user_id] = obj.user.service_profile
            except ServiceProfile.DoesNotExist:
                self._sp_cache[obj.user_id] = None
        return self._sp_cache[obj.user_id]

    def get_name(self, obj):
        u = obj.user
        full = f"{u.first_name or ''} {u.last_name or ''}".strip()
        return full or u.username

    def get_avatar(self, obj):
        request = self.context.get('request')
        if obj.user.profile_pics:
            if request:
                return request.build_absolute_uri(obj.user.profile_pics.url)
            return _ensure_media_https(obj.user.profile_pics.url)
        return None

    def get_bio(self, obj):
        """Artisan about text — independent from social profile (User.about)."""
        return (obj.skills_description or '').strip()

    def get_custom_skills(self, obj):
        rows = obj.custom_skills.exclude(status=ArtisanCustomSkill.STATUS_REJECTED)
        return [{'id': row.id, 'name': row.name, 'status': row.status} for row in rows]

    def get_primary_skill(self, obj):
        skill = obj.skills.first()
        if skill:
            return ArtisanSkillBriefSerializer(skill).data
        return None

    def get_skill_label(self, obj):
        from network.artisan_skill_utils import artisan_public_skill_label

        label = artisan_public_skill_label(obj)
        return label or None

    def get_hourly_rate(self, obj):
        sp = self._service_profile(obj)
        if sp and sp.hourly_rate is not None:
            return float(sp.hourly_rate)
        return None

    def get_availability(self, obj):
        sp = self._service_profile(obj)
        return sp.availability if sp else 'available'

    def get_rating(self, obj):
        from django.db.models import Avg
        avg = obj.user.service_reviews.aggregate(avg=Avg('rating'))['avg']
        return round(float(avg), 2) if avg else 0.0

    def get_review_count(self, obj):
        return obj.user.service_reviews.count()

    def get_completed_jobs(self, obj):
        sp = self._service_profile(obj)
        return sp.completed_jobs_count if sp else 0

    def get_is_verified(self, obj):
        return bool(obj.user.verified)

    def get_portfolio_preview(self, obj):
        photos = obj.work_photos.all()[:3]
        request = self.context.get('request')
        out = []
        for p in photos:
            url = None
            if p.image:
                url = request.build_absolute_uri(p.image.url) if request else p.image.url
            out.append({'id': p.id, 'image_url': url, 'description': ''})
        return out

    def get_latitude(self, obj):
        from network.api.geo_utils import expert_coordinates
        coords = expert_coordinates(obj)
        return coords[0] if coords else None

    def get_longitude(self, obj):
        from network.api.geo_utils import expert_coordinates
        coords = expert_coordinates(obj)
        return coords[1] if coords else None

    def get_distance_km(self, obj):
        distance_map = self.context.get('distance_map') or {}
        if obj.id in distance_map:
            return distance_map[obj.id]
        return None


class GigDirectBookSerializer(serializers.Serializer):
    expert_user_id = serializers.IntegerField()
    skill_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200)
    description = serializers.CharField()
    currency_id = serializers.IntegerField(required=False, allow_null=True)
    scheduled_date = serializers.DateField(required=False, allow_null=True)
    scheduled_time = serializers.TimeField(required=False, allow_null=True)
    state = serializers.CharField(max_length=100)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    area = serializers.CharField(max_length=100, required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    policy_accepted = serializers.BooleanField(default=False)


class GigOpenJobSerializer(serializers.Serializer):
    skill_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200)
    description = serializers.CharField()
    scheduled_date = serializers.DateField(required=False, allow_null=True)
    scheduled_time = serializers.TimeField(required=False, allow_null=True)
    state = serializers.CharField(max_length=100)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    area = serializers.CharField(max_length=100, required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    policy_accepted = serializers.BooleanField(default=False)


class ArtisanWorkPhotoSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ArtisanWorkPhoto
        fields = ['id', 'image', 'image_url', 'order', 'created_at']
        read_only_fields = ['created_at']

    def validate_image(self, value):
        from network.utils.upload_validation import validate_uploaded_image

        err = validate_uploaded_image(value)
        if err:
            raise serializers.ValidationError(err)
        return value

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None


class ArtisanWorkVideoSerializer(serializers.ModelSerializer):
    video_play_url = serializers.SerializerMethodField()

    class Meta:
        model = ArtisanWorkVideo
        fields = ['id', 'video', 'video_url', 'video_play_url', 'order', 'created_at']
        read_only_fields = ['created_at']

    def get_video_play_url(self, obj):
        if obj.video_url:
            return obj.video_url
        if obj.video:
            request = self.context.get('request')
            url = request.build_absolute_uri(obj.video.url) if request else obj.video.url
            return _ensure_media_https(url)
        return None

    def validate(self, data):
        video = data.get('video')
        video_url = (data.get('video_url') or '').strip()
        if not video and not video_url:
            raise serializers.ValidationError('Upload a video file or provide a video link.')
        if video:
            import os
            max_bytes = 200 * 1024 * 1024
            if getattr(video, 'size', 0) > max_bytes:
                raise serializers.ValidationError({
                    'video': (
                        'Video must be 200MB or smaller. '
                        'Upload a shorter clip or add a YouTube link instead.'
                    ),
                })
            name = (getattr(video, 'name', '') or '').lower()
            ext = os.path.splitext(name)[1]
            allowed = {'.mp4', '.mov', '.m4v', '.webm', '.3gp', '.mkv'}
            if ext and ext not in allowed:
                raise serializers.ValidationError({'video': 'Use MP4, MOV, or WebM video.'})
        return data


class ArtisanProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    skills = ArtisanSkillSerializer(many=True, read_only=True)
    custom_skills = ArtisanCustomSkillSerializer(many=True, read_only=True)
    skill_ids = serializers.PrimaryKeyRelatedField(
        many=True, queryset=ArtisanSkill.objects.all(), write_only=True, required=False
    )
    work_photos = ArtisanWorkPhotoSerializer(many=True, read_only=True)
    work_videos = ArtisanWorkVideoSerializer(many=True, read_only=True)

    class Meta:
        model = ArtisanProfile
        fields = [
            'id', 'user', 'country', 'state', 'city', 'latitude', 'longitude',
            'email', 'phone',
            'skills_description', 'skills', 'custom_skills', 'skill_ids', 'is_active',
            'work_photos', 'work_videos', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def create(self, validated_data):
        skill_ids = validated_data.pop('skill_ids', [])
        profile = ArtisanProfile.objects.create(**validated_data)
        if skill_ids:
            profile.skills.set(skill_ids)
        return profile

    def update(self, instance, validated_data):
        skill_ids = validated_data.pop('skill_ids', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if skill_ids is not None:
            instance.skills.set(skill_ids)
        return instance


class ArtisanProfileCreateUpdateSerializer(serializers.ModelSerializer):
    skill_ids = serializers.ListField(child=serializers.IntegerField(), required=False, write_only=True)

    class Meta:
        model = ArtisanProfile
        fields = [
            'country', 'state', 'city', 'latitude', 'longitude',
            'email', 'phone', 'skills_description',
            'skill_ids', 'is_active'
        ]

    def create(self, validated_data):
        skill_ids = validated_data.pop('skill_ids', [])
        validated_data['user'] = self.context['request'].user
        profile = ArtisanProfile.objects.create(**validated_data)
        if skill_ids:
            profile.skills.set(ArtisanSkill.objects.filter(id__in=skill_ids))
        return profile

    def update(self, instance, validated_data):
        skill_ids = validated_data.pop('skill_ids', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if skill_ids is not None:
            instance.skills.set(ArtisanSkill.objects.filter(id__in=skill_ids))
        return instance


class ClientRequestSerializer(serializers.ModelSerializer):
    client = UserSerializer(read_only=True)
    skill = ArtisanSkillSerializer(read_only=True)
    skill_id = serializers.PrimaryKeyRelatedField(
        queryset=ArtisanSkill.objects.all(), write_only=True
    )
    applied_by_me = serializers.SerializerMethodField()
    applications_count = serializers.SerializerMethodField()

    class Meta:
        model = ClientRequest
        fields = [
            'id', 'client', 'country', 'state', 'city', 'skill', 'skill_id',
            'client_name', 'client_email', 'client_phone', 'message', 'status',
            'created_at', 'updated_at', 'applied_by_me', 'applications_count'
        ]
        read_only_fields = ['client', 'created_at', 'updated_at']

    def get_applied_by_me(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.applications.filter(artisan=request.user).exists()

    def get_applications_count(self, obj):
        return getattr(obj, '_applications_count', obj.applications.count())

    def create(self, validated_data):
        validated_data['skill'] = validated_data.pop('skill_id')
        validated_data['client'] = self.context['request'].user
        return super().create(validated_data)


class ClientRequestCreateSerializer(serializers.Serializer):
    country = serializers.CharField(max_length=100)
    state = serializers.CharField(max_length=100)
    city = serializers.CharField(max_length=100)
    skill_id = serializers.IntegerField()
    client_name = serializers.CharField(max_length=200)
    client_email = serializers.EmailField()
    client_phone = serializers.CharField(max_length=30)
    message = serializers.CharField(required=False, allow_blank=True)