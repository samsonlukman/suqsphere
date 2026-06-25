"""REST API for community groups, group posts, comments, and reactions."""
import random

from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework.pagination import PageNumberPagination

from network.models import (
    User,
    Group,
    GroupCategory,
    GroupPost,
    GroupPostImage,
    GroupComment,
    GroupLike,
    GroupSad,
    GroupLove,
    GroupHaha,
    GroupShock,
)
from network.notifications.service import NotificationService
from network.utils.content_filter import validate_user_text
from network.utils.upload_validation import validate_uploaded_image, validate_uploaded_images
from network.api.group_serializers import (
    GroupCategorySerializer,
    CommunityGroupListSerializer,
    GroupPostSerializer,
    GroupCommentSerializer,
)

GROUP_REACTION_MODELS = {
    'like': GroupLike,
    'love': GroupLove,
    'haha': GroupHaha,
    'sad': GroupSad,
    'shock': GroupShock,
}


def _notify_group_members(group, sender, message, notification_type, metadata, skip_user_ids=None):
    skip = set(skip_user_ids or [])
    if sender and sender.is_authenticated:
        skip.add(sender.id)
    for recipient in group.members.exclude(id__in=skip):
        NotificationService.create(
            recipient=recipient,
            sender=sender if sender and sender.is_authenticated else None,
            notification_type=notification_type,
            message=message,
            metadata=metadata,
        )


class GroupPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'


class GroupCategoryListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = GroupCategory.objects.all()
        return Response(GroupCategorySerializer(qs, many=True).data)


class GroupSearchListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        q = (request.query_params.get('q') or '').strip()
        category_id = request.query_params.get('category_id')
        qs = Group.objects.all().select_related('category', 'creator').prefetch_related('members')
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
        if category_id:
            try:
                qs = qs.filter(category_id=int(category_id))
            except ValueError:
                pass
        qs = qs.order_by('-created_at')
        paginator = GroupPagination()
        page = paginator.paginate_queryset(qs, request)
        ser = CommunityGroupListSerializer(page, many=True, context={'request': request})
        return paginator.get_paginated_response(ser.data)


class MyGroupsListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        created = (
            Group.objects.filter(creator=request.user)
            .select_related('category', 'creator')
            .prefetch_related('members')
            .order_by('-created_at')
        )
        joined = (
            Group.objects.filter(members=request.user)
            .exclude(creator=request.user)
            .select_related('category', 'creator')
            .prefetch_related('members')
            .order_by('-created_at')
        )
        created_list = list(created)
        joined_list = list(joined)
        # Discovery on the hub: groups the user is not a member of (same idea as group detail).
        suggested_qs = (
            Group.objects.select_related('category', 'creator')
            .prefetch_related('members')
            .exclude(members=request.user)
        )
        candidate_ids = list(suggested_qs.values_list('pk', flat=True))
        pick_ids = random.sample(candidate_ids, min(10, len(candidate_ids))) if candidate_ids else []
        suggested_list = list(
            Group.objects.select_related('category', 'creator')
            .prefetch_related('members')
            .filter(pk__in=pick_ids)
        )
        order = {gid: i for i, gid in enumerate(pick_ids)}
        suggested_list.sort(key=lambda g: order.get(g.pk, 0))
        ctx = {'request': request}
        return Response({
            'created': CommunityGroupListSerializer(created_list, many=True, context=ctx).data,
            'joined': CommunityGroupListSerializer(joined_list, many=True, context=ctx).data,
            'suggested': CommunityGroupListSerializer(suggested_list, many=True, context=ctx).data,
        })


class GroupDetailAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        group = get_object_or_404(
            Group.objects.select_related('category', 'creator').prefetch_related('members'),
            pk=pk,
        )
        ctx = {'request': request}
        # Use a plain dict so extra keys (suggested_groups) always serialize; older API clients ignore them.
        data = dict(CommunityGroupListSerializer(group, context=ctx).data)
        data['creator_username'] = group.creator.username if group.creator else None
        data['creator_id'] = group.creator_id

        # Other groups this user is not in (exclude current); random sample up to 10 for discovery.
        suggested_qs = (
            Group.objects.select_related('category', 'creator')
            .prefetch_related('members')
            .exclude(pk=pk)
        )
        if request.user.is_authenticated:
            suggested_qs = suggested_qs.exclude(members=request.user)
        candidate_ids = list(suggested_qs.values_list('pk', flat=True))
        pick_ids = random.sample(candidate_ids, min(10, len(candidate_ids))) if candidate_ids else []
        suggested_groups = list(
            Group.objects.select_related('category', 'creator')
            .prefetch_related('members')
            .filter(pk__in=pick_ids)
        )
        # Preserve random order from pick_ids
        order = {gid: i for i, gid in enumerate(pick_ids)}
        suggested_groups.sort(key=lambda g: order.get(g.pk, 0))
        data['suggested_groups'] = CommunityGroupListSerializer(
            suggested_groups, many=True, context=ctx
        ).data
        return Response(data)


class GroupCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_parsers(self):
        from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
        return [MultiPartParser(), FormParser(), JSONParser()]

    def post(self, request):
        name = (request.data.get('name') or '').strip()
        if not name:
            return Response({'error': 'Group name is required.'}, status=status.HTTP_400_BAD_REQUEST)
        err = validate_user_text(name)
        if err:
            return Response(err, status=status.HTTP_400_BAD_REQUEST)
        description = (request.data.get('description') or '').strip()
        if description:
            err = validate_user_text(description)
            if err:
                return Response(err, status=status.HTTP_400_BAD_REQUEST)
        category_id = request.data.get('category_id')
        category = None
        if category_id:
            category = get_object_or_404(GroupCategory, pk=int(category_id))
        group = Group.objects.create(
            name=name[:100],
            description=description or None,
            creator=request.user,
            category=category,
        )
        if request.FILES.get('image'):
            img_err = validate_uploaded_image(request.FILES['image'])
            if img_err:
                return Response({'error': img_err}, status=status.HTTP_400_BAD_REQUEST)
            group.image = request.FILES['image']
            group.save(update_fields=['image'])
        group.members.add(request.user)
        group.save()  # slug
        return Response(
            CommunityGroupListSerializer(group, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class GroupUpdateAPIView(APIView):
    """Group creator can update name, description, category, and profile image."""

    permission_classes = [permissions.IsAuthenticated]

    def get_parsers(self):
        from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
        return [MultiPartParser(), FormParser(), JSONParser()]

    def patch(self, request, pk):
        group = get_object_or_404(
            Group.objects.select_related('category', 'creator').prefetch_related('members'),
            pk=pk,
        )
        if group.creator_id != request.user.id:
            return Response(
                {'error': 'Only the group creator can update this group.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if 'name' in request.data:
            name = (request.data.get('name') or '').strip()
            if not name:
                return Response({'error': 'Group name cannot be empty.'}, status=status.HTTP_400_BAD_REQUEST)
            err = validate_user_text(name)
            if err:
                return Response(err, status=status.HTTP_400_BAD_REQUEST)
            group.name = name[:100]
        if 'description' in request.data:
            description = (request.data.get('description') or '').strip()
            if description:
                err = validate_user_text(description)
                if err:
                    return Response(err, status=status.HTTP_400_BAD_REQUEST)
            group.description = description or None
        if 'category_id' in request.data:
            raw = request.data.get('category_id')
            if raw in (None, '', 'null'):
                group.category = None
            else:
                try:
                    group.category = get_object_or_404(GroupCategory, pk=int(raw))
                except (TypeError, ValueError):
                    return Response({'error': 'Invalid category.'}, status=status.HTTP_400_BAD_REQUEST)
        if request.FILES.get('image'):
            img_err = validate_uploaded_image(request.FILES['image'])
            if img_err:
                return Response({'error': img_err}, status=status.HTTP_400_BAD_REQUEST)
            group.image = request.FILES['image']
        group.save()
        return Response(CommunityGroupListSerializer(group, context={'request': request}).data)


class GroupJoinAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        group = get_object_or_404(Group, pk=pk)
        if group.members.filter(pk=request.user.pk).exists():
            return Response({'status': 'already_member'})
        group.members.add(request.user)
        _notify_group_members(
            group,
            request.user,
            f'{request.user.username} joined {group.name}.',
            'group_join',
            {'group_id': group.id},
            skip_user_ids=[request.user.id],
        )
        return Response(CommunityGroupListSerializer(group, context={'request': request}).data)


class GroupLeaveAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        group = get_object_or_404(Group, pk=pk)
        if group.creator_id == request.user.id:
            return Response(
                {'error': 'Group creator cannot leave. Remove members or contact support.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        group.members.remove(request.user)
        return Response({'status': 'left'})


class GroupRemoveMemberAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk, user_id):
        group = get_object_or_404(Group, pk=pk)
        if group.creator_id != request.user.id:
            return Response({'error': 'Only the group creator can remove members.'}, status=status.HTTP_403_FORBIDDEN)
        if int(user_id) == request.user.id:
            return Response({'error': 'Cannot remove yourself this way.'}, status=status.HTTP_400_BAD_REQUEST)
        target = get_object_or_404(User, pk=user_id)
        group.members.remove(target)
        NotificationService.create(
            recipient=target,
            sender=request.user,
            notification_type='group_removed',
            message=f'You were removed from the group "{group.name}".',
            metadata={'group_id': group.id},
        )
        return Response({'status': 'removed'})


class GroupPostListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, group_id):
        group = get_object_or_404(Group, pk=group_id)
        if not group.members.filter(pk=request.user.pk).exists():
            return Response({'error': 'Join the group to see posts.'}, status=status.HTTP_403_FORBIDDEN)
        posts = (
            GroupPost.objects.filter(group=group)
            .select_related('user')
            .prefetch_related(
                'group_post_images',
                'group_postComment__author',
                'group_post_like',
                'group_postSad',
                'group_postLove',
                'group_postHaha',
                'group_postShock',
            )
            .order_by('-timestamp')
        )
        paginator = GroupPagination()
        page = paginator.paginate_queryset(posts, request)
        ser = GroupPostSerializer(page, many=True, context={'request': request})
        return paginator.get_paginated_response(ser.data)


class GroupPostCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_parsers(self):
        from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
        return [MultiPartParser(), FormParser(), JSONParser()]

    def post(self, request, group_id):
        group = get_object_or_404(Group, pk=group_id)
        if not group.members.filter(pk=request.user.pk).exists():
            return Response({'error': 'Join the group to post.'}, status=status.HTTP_403_FORBIDDEN)
        post_content = (request.data.get('post_content') or '').strip()
        post_images = request.FILES.getlist('post_images[]') or request.FILES.getlist('post_images')
        if not post_content and not post_images:
            return Response({'error': 'Post must contain text or an image.'}, status=status.HTTP_400_BAD_REQUEST)
        if post_content:
            err = validate_user_text(post_content)
            if err:
                return Response(err, status=status.HTTP_400_BAD_REQUEST)
        if len(post_images) > 1:
            return Response({'error': 'A post cannot have more than one image.'}, status=status.HTTP_400_BAD_REQUEST)
        img_err = validate_uploaded_images(post_images)
        if img_err:
            return Response({'error': img_err}, status=status.HTTP_400_BAD_REQUEST)
        post = GroupPost.objects.create(
            group=group,
            user=request.user,
            postContent=post_content,
        )
        for image in post_images:
            GroupPostImage.objects.create(postContent=post, post_image=image)
        _notify_group_members(
            group,
            request.user,
            f'{request.user.username} posted in {group.name}.',
            'group_post',
            {'group_id': group.id, 'group_post_id': post.id},
            skip_user_ids=[request.user.id],
        )
        post = (
            GroupPost.objects.filter(pk=post.pk)
            .select_related('user')
            .prefetch_related(
                'group_post_images',
                'group_postComment__author',
                'group_post_like',
                'group_postSad',
                'group_postLove',
                'group_postHaha',
                'group_postShock',
            )
            .first()
        )
        return Response(GroupPostSerializer(post, context={'request': request}).data, status=status.HTTP_201_CREATED)


class GroupPostDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        post = get_object_or_404(
            GroupPost.objects.select_related('user', 'group')
            .prefetch_related(
                'group_post_images',
                'group_postComment__author',
                'group_post_like',
                'group_postSad',
                'group_postLove',
                'group_postHaha',
                'group_postShock',
            ),
            pk=pk,
        )
        if not post.group.members.filter(pk=request.user.pk).exists():
            return Response({'error': 'Join the group to view this post.'}, status=status.HTTP_403_FORBIDDEN)
        return Response(GroupPostSerializer(post, context={'request': request}).data)


class GroupCommentListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        group_post_id = request.query_params.get('group_post_id')
        if not group_post_id:
            return Response({'error': 'group_post_id required'}, status=status.HTTP_400_BAD_REQUEST)
        post = get_object_or_404(GroupPost, pk=group_post_id)
        if not post.group.members.filter(pk=request.user.pk).exists():
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        qs = GroupComment.objects.filter(post=post).select_related('author').order_by('timestamp')
        return Response(GroupCommentSerializer(qs, many=True, context={'request': request}).data)

    def post(self, request):
        group_post_id = request.data.get('group_post_id')
        message = (request.data.get('message') or '').strip()
        if not group_post_id or not message:
            return Response({'error': 'group_post_id and message are required.'}, status=status.HTTP_400_BAD_REQUEST)
        err = validate_user_text(message)
        if err:
            return Response(err, status=status.HTTP_400_BAD_REQUEST)
        post = get_object_or_404(GroupPost, pk=int(group_post_id))
        if not post.group.members.filter(pk=request.user.pk).exists():
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        comment = GroupComment.objects.create(author=request.user, post=post, message=message)
        owner = post.user
        if owner and owner != request.user:
            NotificationService.create(
                recipient=owner,
                sender=request.user,
                notification_type='comment',
                message=f'{request.user.username} commented on your group post.',
                metadata={'group_post_id': post.id, 'group_id': post.group_id, 'comment_id': comment.id},
            )
        return Response(GroupCommentSerializer(comment, context={'request': request}).data, status=status.HTTP_201_CREATED)


class GroupReactionCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, post_id, reaction_type):
        post = get_object_or_404(GroupPost, pk=post_id)
        if not post.group.members.filter(pk=request.user.pk).exists():
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        if reaction_type not in GROUP_REACTION_MODELS:
            return Response({'error': 'Invalid reaction type'}, status=status.HTTP_400_BAD_REQUEST)
        user = request.user
        model_class = GROUP_REACTION_MODELS[reaction_type]
        existing_types = []
        for rt, cls in GROUP_REACTION_MODELS.items():
            if cls.objects.filter(user=user, post=post).exists():
                existing_types.append(rt)
        if reaction_type in existing_types:
            model_class.objects.filter(user=user, post=post).delete()
            return Response({'status': 'removed', 'reaction_type': reaction_type})
        for _, cls in GROUP_REACTION_MODELS.items():
            cls.objects.filter(user=user, post=post).delete()
        model_class.objects.create(user=user, post=post)
        if post.user and post.user != user:
            NotificationService.create(
                recipient=post.user,
                sender=user,
                notification_type='reaction',
                message=f'{user.username} reacted to your group post.',
                metadata={'group_post_id': post.id, 'group_id': post.group_id, 'reaction_type': reaction_type},
            )
        return Response({'status': 'set', 'reaction_type': reaction_type}, status=status.HTTP_201_CREATED)


class GroupMembersListAPIView(APIView):
    """Members of a group (any member can view; app shows remove only to creator)."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        group = get_object_or_404(Group.objects.prefetch_related('members'), pk=pk)
        if not group.members.filter(pk=request.user.pk).exists():
            return Response({'error': 'Join the group to see members.'}, status=status.HTTP_403_FORBIDDEN)
        from network.api.serializers import UserSerializer
        return Response({
            'members': UserSerializer(group.members.all(), many=True, context={'request': request}).data,
            'creator_id': group.creator_id,
        })
