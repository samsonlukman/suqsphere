"""Serializers for community groups (Group / GroupPost / GroupComment)."""
from rest_framework import serializers
from network.models import (
    Group,
    GroupCategory,
    GroupPost,
    GroupPostImage,
    GroupComment,
    User,
)
from network.api.serializers import UserSerializer, _ensure_media_https


class GroupCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = GroupCategory
        fields = ['id', 'name']


class CommunityGroupListSerializer(serializers.ModelSerializer):
    """Compact group card for lists & search."""
    category = GroupCategorySerializer(read_only=True)
    image_url = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()
    is_member = serializers.SerializerMethodField()
    is_creator = serializers.SerializerMethodField()
    share_url = serializers.SerializerMethodField()

    class Meta:
        model = Group
        fields = [
            'id', 'name', 'slug', 'description', 'category', 'image_url',
            'member_count', 'is_member', 'is_creator', 'created_at', 'share_url',
        ]

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get('request')
        if request:
            return _ensure_media_https(request.build_absolute_uri(obj.image.url))
        return obj.image.url

    def get_member_count(self, obj):
        return obj.members.count()

    def get_is_member(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user or not user.is_authenticated:
            return False
        return obj.members.filter(pk=user.pk).exists()

    def get_is_creator(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        if not user or not user.is_authenticated:
            return False
        return obj.creator_id == user.id

    def get_share_url(self, obj):
        from django.conf import settings
        base = getattr(settings, 'FRONTEND_URL', 'https://suqsphere.com').rstrip('/')
        return f'{base}/join-group/{obj.pk}/'


class GroupPostImageSerializer(serializers.ModelSerializer):
    post_image = serializers.SerializerMethodField()

    class Meta:
        model = GroupPostImage
        fields = ['id', 'post_image']

    def get_post_image(self, obj):
        if not obj.post_image:
            return None
        request = self.context.get('request')
        if request:
            return _ensure_media_https(request.build_absolute_uri(obj.post_image.url))
        return obj.post_image.url


class GroupCommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = GroupComment
        fields = ['id', 'author', 'message', 'timestamp']


class GroupPostSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    group_post_images = GroupPostImageSerializer(many=True, read_only=True)
    comments = GroupCommentSerializer(many=True, read_only=True, source='group_postComment')
    total_likes = serializers.SerializerMethodField()
    total_sads = serializers.SerializerMethodField()
    total_loves = serializers.SerializerMethodField()
    total_hahas = serializers.SerializerMethodField()
    total_shocks = serializers.SerializerMethodField()
    total_reactions = serializers.SerializerMethodField()
    total_comments = serializers.SerializerMethodField()

    class Meta:
        model = GroupPost
        fields = [
            'id', 'user', 'postContent', 'timestamp', 'group_post_images', 'comments',
            'total_likes', 'total_sads', 'total_loves', 'total_hahas', 'total_shocks',
            'total_reactions', 'total_comments',
        ]

    def get_total_likes(self, obj):
        return obj.group_post_like.count()

    def get_total_sads(self, obj):
        return obj.group_postSad.count()

    def get_total_loves(self, obj):
        return obj.group_postLove.count()

    def get_total_hahas(self, obj):
        return obj.group_postHaha.count()

    def get_total_shocks(self, obj):
        return obj.group_postShock.count()

    def get_total_reactions(self, obj):
        return (
            obj.group_post_like.count()
            + obj.group_postSad.count()
            + obj.group_postLove.count()
            + obj.group_postHaha.count()
            + obj.group_postShock.count()
        )

    def get_total_comments(self, obj):
        return obj.group_postComment.count()
