import logging
import os
from datetime import datetime

logger = logging.getLogger(__name__)
from django.db.models import F, ExpressionWrapper, DateTimeField, Value
from django.db.models.functions import Coalesce
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.db import IntegrityError, transaction
from django.http import HttpResponseForbidden, HttpResponseBadRequest, Http404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponseRedirect
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly, AllowAny
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import render, get_object_or_404, redirect
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from network.email_service import EmailService
from django.utils.encoding import force_bytes, force_str
from rest_framework.pagination import LimitOffsetPagination
from django.contrib.auth.views import (
    PasswordResetView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
)
from django.urls import reverse, reverse_lazy
from rest_framework.pagination import PageNumberPagination
from django.contrib import messages
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.db.models import Q, Count
from network.models import *
from network.forms import GroupForm, LibraryDocumentForm, VideoForm, RegistrationForm
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import *

from network.embedly_operator import augment_user_api_dict

from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db.models import Q
from network.models import *
from network.utils.video_transcode import (
    ensure_media_file_world_readable,
    generate_reel_thumbnail,
    normalize_reel_video_for_playback,
)
from .serializers import *
from django.contrib.auth import get_user_model
from django.contrib.auth import login, logout
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.middleware.csrf import get_token
from rest_framework import status, generics, permissions
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.generics import RetrieveAPIView
from rest_framework.filters import OrderingFilter
from rest_framework.generics import RetrieveUpdateDestroyAPIView
from rest_framework.generics import ListCreateAPIView
from rest_framework.generics import RetrieveUpdateDestroyAPIView
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.authtoken.models import Token
from django.views.generic import TemplateView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404
from network.notifications.service import NotificationService
from network.notifications.post_create import deliver_post_created_notifications
from django.db import transaction
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from network.api.authentication import LenientTokenAuthentication

from django.http import JsonResponse
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.contrib.auth.views import PasswordResetView
from rest_framework.exceptions import ValidationError as DRFValidationError
from network.embedly_client import EmbedlyAPIError
from network.embedly_service import provision_embedly_wallet

User = get_user_model()

from network.moderation_utils import (
    blocked_user_ids_for_feed,
    filter_posts_for_viewer,
    filter_products_for_viewer,
    filter_reels_for_viewer,
)
from network.utils.content_filter import validate_user_text

from django.http import HttpRequest
from rest_framework.pagination import PageNumberPagination
from django.conf import settings

class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 20

    def get_next_link(self):
        url = super().get_next_link()
        if url and settings.DEBUG is False:
            # Force HTTPS in production
            url = url.replace('http://', 'https://')
        return url

    def get_previous_link(self):
        url = super().get_previous_link()
        if url and settings.DEBUG is False:
            # Force HTTPS in production
            url = url.replace('http://', 'https://')
        return url
def _lite_feed(request):
    return str(request.query_params.get("lite") or "").lower() in {"1", "true", "yes"}


def _feed_post_page(request, posts):
    """Paginate first, then count reactions only for this page."""
    posts = posts.select_related("user").prefetch_related("post_images")
    paginator = CustomPagination()
    page_posts = paginator.paginate_queryset(posts, request) or []
    ids = [post.id for post in page_posts]
    if ids:
        annotated = {
            post.id: post
            for post in Post.objects.filter(id__in=ids)
            .select_related("user")
            .prefetch_related("post_images")
            .annotate(
                total_likes=Count("post_like", distinct=True),
                total_sads=Count("postSad", distinct=True),
                total_loves=Count("postLove", distinct=True),
                total_hahas=Count("postHaha", distinct=True),
                total_shocks=Count("postShock", distinct=True),
                total_comments=Count("postComment", distinct=True),
            )
        }
        page_posts = [annotated[post_id] for post_id in ids if post_id in annotated]
    return paginator, page_posts


#user gets posts from friends only
class IndexView(APIView):
    """
    API view for the index page
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        lite = _lite_feed(request)

        # Users followed by the current user
        following = Follow.objects.filter(follower=user).values_list('following', flat=True)

        # Users following the current user
        followers = Follow.objects.filter(following=user).values_list('follower', flat=True)

        # Users who follow the current user but are not followed back
        following_only = User.objects.filter(id__in=followers).exclude(id__in=following)

        # Friends (users who are both following and followed by the current user)
        friends = set(following).intersection(followers)
        
        # Users the current user follows but who don't follow back
        following_only_ids = set(following) - friends

        # Posts by friends and users the current user follows (but don't follow back)
        all_users_to_show = list(friends) + list(following_only_ids)
        posts = filter_posts_for_viewer(
            Post.objects.filter(user__in=all_users_to_show).order_by('-pinned', '-timestamp'),
            user,
        )
        posts_paginator, page_posts = _feed_post_page(request, posts)
        post_ser = FeedPostSerializer if lite else PostSerializer
        posts_serializer = post_ser(page_posts, many=True, context={'request': request})

        if lite:
            return posts_paginator.get_paginated_response({
                "posts": posts_serializer.data,
            })

        # Reels by friends and users the current user follows
        reels = Reel.objects.filter(user__in=all_users_to_show).select_related('user').prefetch_related(
            'reel_likes', 'reel_comments__author'
        ).order_by('-timestamp')
        reels = filter_reels_for_viewer(reels, user)

        # Paginate posts and reels separately. One paginator used twice
        # overwrites `next`, so the feed stopped after the first page.
        reels_paginator = CustomPagination()
        page_reels = reels_paginator.paginate_queryset(reels, request)

        suggested_groups = Group.objects.exclude(members=user)[:8]
        groups = Group.objects.filter(members=user)[:20]
        is_member = groups.exists()
        is_not_member = not is_member

        random_products = list(
            filter_products_for_viewer(
                Product.objects.filter(is_active=True, is_sold_out=False),
                user,
            ).prefetch_related('images').order_by('-id')[:5]
        )

        reels_serializer = ReelSerializer(page_reels, many=True, context={'request': request})
        groups_serializer = GroupSerializer(groups, many=True)
        suggested_groups_serializer = GroupSerializer(suggested_groups, many=True)
        following_only_serializer = UserSerializer(following_only, many=True, context={'request': request})
        random_products_serializer = ProductSerializer(random_products, many=True, context={'request': request})

        return posts_paginator.get_paginated_response({
            "is_member": is_member,
            "is_not_member": is_not_member,
            "following_only": following_only_serializer.data,
            "suggested_groups": suggested_groups_serializer.data,
            "posts": posts_serializer.data,
            "reels": reels_serializer.data,
            "groups": groups_serializer.data,
            "random_products": random_products_serializer.data,
        })

class GlobalSearchAPIView(APIView):
    """
    API view for global search across users and posts based on a query string.
    Endpoint: /api/search/?q=<query>
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, *args, **kwargs):
        query = request.query_params.get('q', None)
        
        if not query:
            # Return an empty set or a message if no query is provided
            return Response({
                'message': 'Please provide a search query using the "q" parameter.',
                'users': [],
                'posts': [],
                'total_user_results': 0,
                'total_post_results': 0,
            }, status=status.HTTP_200_OK)

        # 1. --- Search Users ---
        # Only search active users
        users_queryset = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        ).distinct().order_by('-last_name') # Order users for better presentation
        if request.user.is_authenticated:
            b = blocked_user_ids_for_feed(request.user)
            if b:
                users_queryset = users_queryset.exclude(id__in=b)

        # 2. --- Search Posts ---
        # Search active posts, including content, user, and comment messages
        # Note: We need to use postComment__message__icontains=query to search comments
        # and then use distinct() to get unique posts.
        posts_queryset = Post.objects.filter(
            Q(postContent__icontains=query) |
            Q(user__username__icontains=query) |
            Q(postComment__message__icontains=query)
        ).distinct().order_by('-timestamp')
        posts_queryset = filter_posts_for_viewer(
            posts_queryset,
            request.user if request.user.is_authenticated else None,
        )

        # 3. --- Prepare Context for nested serializers ---
        # The context is required for CommentSerializer's get_liked_by_me method
        serializer_context = {'request': request}
        
        # 4. --- Serialize Data ---
        user_serializer = UserSerializer(users_queryset, many=True, context=serializer_context)
        post_serializer = PostSerializer(posts_queryset, many=True, context=serializer_context)

        # 5. --- Final Response Structure ---
        # Use the SocialMediaSearchSerializer to structure the final output
        response_data = {
            'users': user_serializer.data,
            'posts': post_serializer.data,
            'total_user_results': users_queryset.count(),
            'total_post_results': posts_queryset.count(),
        }

        # Instead of instantiating the SocialMediaSearchSerializer with response_data
        # (which requires setting fields explicitly), we return the structured dictionary directly.
        # This is simpler and avoids unnecessary nested serialization overhead for a custom response structure.
        return Response(response_data, status=status.HTTP_200_OK)
    
#For user to get random post
class RandomPostsView(APIView):
    """
    API view to get all posts without any filter, ordered by latest.
    Allow unauthenticated GET so guests can browse posts.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        user = request.user if request.user.is_authenticated else None

        lite = _lite_feed(request)
        posts = filter_posts_for_viewer(
            Post.objects.order_by('-pinned', '-timestamp'),
            user,
        )
        paginator, page_posts = _feed_post_page(request, posts)

        post_ser = FeedPostSerializer if lite else PostSerializer
        posts_serializer = post_ser(page_posts, many=True, context={'request': request})
        posts_data = posts_serializer.data
        if lite:
            return paginator.get_paginated_response({"posts": posts_data})

        # Add friend status to each post (only when user is authenticated)
        if user:
            post_user_ids = [post.user.id for post in page_posts if post.user]
            following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
            followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)
            friends_ids = set(following_ids).intersection(followers_ids)
            pending_sent_requests = FriendRequest.objects.filter(
                requester=user,
                status='pending'
            ).values_list('requested_id', flat=True)
            for post_data in posts_data:
                post_user_id = post_data.get('user', {}).get('id')
                if post_user_id and post_user_id != user.id:
                    post_data['is_friend'] = post_user_id in friends_ids
                    post_data['friend_request_pending'] = post_user_id in pending_sent_requests
                else:
                    post_data['is_friend'] = False
                    post_data['friend_request_pending'] = False
        else:
            for post_data in posts_data:
                post_data['is_friend'] = False
                post_data['friend_request_pending'] = False
        
        random_products = list(
            filter_products_for_viewer(
                Product.objects.filter(is_active=True, is_sold_out=False),
                user,
            ).prefetch_related('images').order_by('-id')[:5]
        )
        random_products_serializer = ProductSerializer(random_products, many=True, context={'request': request})

        return paginator.get_paginated_response({
            "posts": posts_data,
            "random_products": random_products_serializer.data,
        })
class ProfileView(APIView):
    """
    API view for user profile.
    Returns details for the profile specified by user_id,
    and also indicates if the requesting user follows them.
    """
    permission_classes = [permissions.IsAuthenticated] # Or [permissions.IsAuthenticatedOrReadOnly] if public profiles

    def get(self, request, user_id):
        # The requesting user (currently logged-in user)
        requesting_user = request.user 
        
        try:
            # The user whose profile is being viewed (the actual profile user)
            profile_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

        # Check if the requesting_user follows this profile_user (this is correct)
        is_following = False
        if requesting_user.is_authenticated:
            is_following = Follow.objects.filter(
                follower=requesting_user,
                following=profile_user
            ).exists()

        # --- CRITICAL FIX START: Calculate connections for `profile_user` ---
        
        # Who does `profile_user` follow?
        profile_user_following_ids = list(
            Follow.objects.filter(follower=profile_user).values_list('following', flat=True)
        )
        # Who follows `profile_user`?
        profile_user_follower_ids = list(
            Follow.objects.filter(following=profile_user).values_list('follower', flat=True)
        )

        # Friends of `profile_user` (mutual following)
        profile_user_friends_ids = set(profile_user_following_ids).intersection(profile_user_follower_ids)

        # Check friend request status
        is_friend = False
        friend_request_status = None  # 'pending_sent', 'pending_received', 'none'
        if requesting_user.is_authenticated and requesting_user.id != profile_user.id:
            # Check if already friends
            is_friend = requesting_user.id in profile_user_friends_ids
            
            if not is_friend:
                # Check if there's a pending request from requester to profile_user
                sent_request = FriendRequest.objects.filter(
                    requester=requesting_user,
                    requested=profile_user,
                    status='pending'
                ).exists()
                
                if sent_request:
                    friend_request_status = 'pending_sent'
                else:
                    # Check if there's a pending request from profile_user to requester
                    received_request = FriendRequest.objects.filter(
                        requester=profile_user,
                        requested=requesting_user,
                        status='pending'
                    ).exists()
                    
                    if received_request:
                        friend_request_status = 'pending_received'
                    else:
                        friend_request_status = 'none'

        is_own_profile = requesting_user.is_authenticated and requesting_user.id == profile_user.id
        can_view_connection_ids = is_own_profile or is_friend

        # --- CRITICAL FIX END ---

        # Get `profile_user`'s posts (this part was already correct)
        posts = Post.objects.filter(user=profile_user).annotate(
            total_likes=Count('post_like'),
            total_sads=Count('postSad'),
            total_loves=Count('postLove'),
            total_hahas=Count('postHaha'),
            total_shocks=Count('postShock'),
        ).prefetch_related('postComment__author', 'post_images').order_by('-pinned', '-timestamp')
        posts = filter_posts_for_viewer(posts, requesting_user)
        profile_reels_count = Reel.objects.filter(user=profile_user, moderation_removed=False).count()

        # Paginate posts (assuming CustomPagination is defined and imported)
        # from .your_pagination_module import CustomPagination 
        paginator = CustomPagination() # Replace CustomPagination with your actual pagination class
        page_posts = paginator.paginate_queryset(posts, request)

        # Serialize data
        posts_serializer = PostSerializer(page_posts, many=True, context={'request': request})
        user_serializer = UserSerializer(profile_user, context={'request': request}) # Serialize the profile_user

        return paginator.get_paginated_response({
            "user": user_serializer.data,              # Data for the profile being viewed
            "posts": posts_serializer.data,            # Posts of the profile being viewed
            "is_following": is_following,              # If the requesting_user follows profile_user
            "is_friend": is_friend,                    # If the requesting_user and profile_user are friends
            "friend_request_status": friend_request_status,  # Friend request status
            
            # Legacy mobile builds use followers_count/.length and ID lists for connection modals.
            # Keep array shape until the next app store release; new clients can use followers_ids.
            "followers_count": list(profile_user_follower_ids),
            "following_count": list(profile_user_following_ids),
            "followers_ids": profile_user_follower_ids if can_view_connection_ids else [],
            "following_ids": profile_user_following_ids if can_view_connection_ids else [],
            "friends": list(profile_user_friends_ids),
            # Keep both keys for compatibility with existing/new clients
            "reels_count": profile_reels_count,
            "videos_count": profile_reels_count,
        })

    
class FollowUnfollowView(APIView):
    """
    API view to follow/unfollow a user
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        try:
            user_to_follow = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

        if request.user == user_to_follow:
            return Response({"error": "You cannot follow yourself"}, status=status.HTTP_400_BAD_REQUEST)

        follow_relation, created = Follow.objects.get_or_create(
            follower=request.user,
            following=user_to_follow
        )

        if not created:
            follow_relation.delete()
            action = "unfollowed"
        else:
            action = "followed"

            # 🔔 Send notification for new follow (with user_id for deep link to follower's profile)
            NotificationService.create(
                recipient=user_to_follow,
                sender=request.user,
                notification_type='follow',
                message=f"{request.user.username} started following you.",
                metadata={'user_id': request.user.id}
            )

        return Response({
            "status": "success",
            "action": action,
            "followers_count": user_to_follow.followers.count(),
            "following_count": request.user.following.count()
        }, status=status.HTTP_200_OK)
      


_POST_CREATE_AUTH = [LenientTokenAuthentication, SessionAuthentication]


@method_decorator(csrf_exempt, name="dispatch")
class CreatePostAPIView(APIView):
    """Feed post create. CSRF-exempt + token cookie so store builds (axios + cookies only) work."""
    authentication_classes = _POST_CREATE_AUTH
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    MAX_POST_IMAGES = 5

    @transaction.atomic
    def post(self, request):
        try:
            post_content = request.data.get("post_content", "").strip()
            post_images = request.FILES.getlist("post_images[]")

            if not post_content and not post_images:
                return Response(
                    {"error": "Post must contain either text or an image."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if post_content:
                err = validate_user_text(post_content)
                if err:
                    return Response(err, status=status.HTTP_400_BAD_REQUEST)

            if post_content:
                import re
                word_count = len([word for word in re.findall(r'\b\w+\b', post_content) if word])
                if word_count > 5000:
                    return Response(
                        {"error": f"Post cannot exceed 5000 words. Your post has {word_count} words."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            if len(post_images) > self.MAX_POST_IMAGES:
                return Response(
                    {"error": f"A post cannot have more than {self.MAX_POST_IMAGES} images."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            from network.utils.upload_validation import validate_uploaded_image

            for image in post_images:
                img_err = validate_uploaded_image(image)
                if img_err:
                    return Response({"error": img_err}, status=status.HTTP_400_BAD_REQUEST)

            post = Post.objects.create(
                postContent=post_content,
                user=request.user,
            )

            for image in post_images:
                PostImage.objects.create(
                    postContent=post,
                    post_image=image,
                )

            tagged_user_ids = request.data.getlist("tagged_users[]")
            if tagged_user_ids:
                for user_id in tagged_user_ids:
                    try:
                        tagged_user = User.objects.get(id=int(user_id))
                        if tagged_user != request.user:
                            PostTag.objects.create(post=post, tagged_user=tagged_user)
                    except (User.DoesNotExist, ValueError):
                        continue
            
            post_id = post.id
            author_id = request.user.id
            transaction.on_commit(
                lambda: deliver_post_created_notifications(post_id, author_id)
            )

            serializer = PostSerializer(post, context={"request": request})
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.exception("CreatePostAPIView failed for user=%s", getattr(request.user, "pk", None))
            return Response(
                {"error": "Could not create post. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


            
    
class CommentPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'


class CommentListCreateView(ListCreateAPIView):
    serializer_class = CommentSerializer
    pagination_class = None
    filter_backends = [OrderingFilter]
    ordering = ['timestamp']
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Return top-level comments for a post, with replies and likes prefetched
        to reduce N+1 queries.
        """
        post_id = self.request.query_params.get('post_id')
        queryset = Comment.objects.filter(parent__isnull=True)

        if post_id:
            queryset = queryset.filter(post_id=post_id)

        queryset = queryset.select_related('author').prefetch_related(
            'replies__author',
            'replies__replies__author',
            'replies__tagged_users__tagged_user',
            'replies__replies__tagged_users__tagged_user',
            'comment_likes',
            'replies__comment_likes',
            'replies__replies__comment_likes',
            'tagged_users__tagged_user',
        ).order_by('-timestamp')

        return queryset.distinct()

    def perform_create(self, serializer):
        """
        Create a new comment, handle @ mentions, and send notifications.
        """
        user = self.request.user
        if not user.is_authenticated:
            raise PermissionDenied("Authentication is required to post a comment.")

        serializer.save(author=user)

        comment = serializer.instance
        post_owner = comment.post.user
        comment_message = serializer.validated_data.get('message', '')

        # If this is a reply, notify the parent comment author (avoid self + avoid duplicate if same as post owner)
        parent_comment = getattr(comment, "parent", None)
        if parent_comment and parent_comment.author and parent_comment.author != user and parent_comment.author != post_owner:
            NotificationService.create(
                recipient=parent_comment.author,
                sender=user,
                notification_type='reply',
                message=f"{user.username} replied to your comment.",
                metadata={
                    'post_id': comment.post.id,
                    'comment_id': comment.id,
                    'parent_comment_id': parent_comment.id,
                }
            )

        # Notify the post owner if someone else comments
        if post_owner != user:
            NotificationService.create(
                recipient=post_owner,
                sender=user,
                notification_type='comment',
                message=f"{user.username} commented on your post.",
                metadata={'post_id': comment.post.id, 'comment_id': comment.id},
                push_extra={'target_username': post_owner.username}
            )

        # 🔔 Notify commenter's friends (so they see "X commented on Y's post")
        following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
        followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)
        friends_ids = set(following_ids).intersection(set(followers_ids))
        friends_ids.discard(post_owner.id)
        friends_ids.discard(user.id)
        for fid in friends_ids:
            friend = User.objects.filter(id=fid).first()
            if friend:
                NotificationService.create(
                    recipient=friend,
                    sender=user,
                    notification_type='comment',
                    message=f"{user.username} commented on {post_owner.username}'s post.",
                    metadata={'post_id': comment.post.id, 'comment_id': comment.id},
                    push_extra={'target_username': post_owner.username}
                )

        # 🔔 Handle @ Mentions in comment content
        import re
        mention_pattern = r'@(\w+)'
        mentioned_usernames = re.findall(mention_pattern, comment_message)
        mentioned_users_set = set()
        for username in mentioned_usernames:
            try:
                mentioned_user = User.objects.get(username=username)
                # Only notify if not the comment author and not the post owner (already notified above)
                if mentioned_user.id != user.id and mentioned_user.id != post_owner.id:
                    NotificationService.create(
                        recipient=mentioned_user,
                        sender=user,
                        notification_type='mention',
                        message=f"{user.username} mentioned you in a comment.",
                        metadata={'post_id': comment.post.id, 'comment_id': comment.id}
                    )
                    mentioned_users_set.add(mentioned_user.id)
                    # Create CommentTag for mentioned users
                    CommentTag.objects.get_or_create(comment=comment, tagged_user=mentioned_user)
            except User.DoesNotExist:
                continue




class CommentLikeToggleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, format=None):
        """
        Toggle a like on a comment. If already liked, unlike it.
        Send a notification to the comment author if it's a new like.
        """
        comment = get_object_or_404(Comment, pk=pk)
        user = request.user

        try:
            # If the user already liked the comment, unlike it
            comment_like = CommentLike.objects.get(user=user, comment=comment)
            comment_like.delete()
            liked = False
        except CommentLike.DoesNotExist:
            # Otherwise, create a new like
            CommentLike.objects.create(user=user, comment=comment)
            liked = True

            # Notify the comment author (avoid notifying self); include post_id for deep link to post
            if comment.author != user:
                NotificationService.create(
                    recipient=comment.author,
                    sender=user,
                    notification_type='comment',
                    message=f"{user.username} liked your comment.",
                    metadata={'comment_id': comment.id, 'post_id': comment.post.id}
                )

        # Update likes count
        likes_count = CommentLike.objects.filter(comment=comment).count()

        return Response({
            "comment_id": comment.id,
            "liked": liked,  # Whether current user likes it now
            "likes_count": likes_count  # Updated total count
        }, status=status.HTTP_200_OK)


class CommentDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = CommentSerializer
    queryset = Comment.objects.all()
    permission_classes = [IsAuthenticated]

    def perform_update(self, serializer):
        """Ensure only the author can update the comment."""
        if self.get_object().author != self.request.user:
            raise PermissionDenied("You do not have permission to edit this comment.")
        serializer.save()

    def perform_destroy(self, instance):
        """Ensure only the author can delete the comment."""
        if instance.author != self.request.user:
            raise PermissionDenied("You do not have permission to delete this comment.")
        instance.delete()

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_details(request):
    user = request.user
    serializer = UserSerializer(user, context={"request": request})
    return Response(augment_user_api_dict(serializer.data, user))

class UserRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer


class PostDetailView(RetrieveAPIView):
    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        # If a browser opens the API URL, redirect to the public share URL
        # without requiring authentication or exposing JSON.
        accept = (self.request.META.get("HTTP_ACCEPT") or "").lower()
        if "text/html" in accept:
            return [AllowAny()]
        return super().get_permissions()

    def get_queryset(self):
        return Post.objects.prefetch_related(
            'post_like', 'postSad', 'postLove', 'postHaha', 'postShock'
        )
    
    def retrieve(self, request, *args, **kwargs):
        accept = (request.META.get("HTTP_ACCEPT") or "").lower()
        if "text/html" in accept:
            post_id = kwargs.get("pk")
            return redirect(f"/post_content/{post_id}")
        instance = self.get_object()
        serializer = self.get_serializer(instance, context={'request': request})
        return Response(serializer.data)


class PostUpdateDeleteView(APIView):
    """Update or delete a post"""
    permission_classes = [IsAuthenticated]

    def put(self, request, post_id):
        """Update post content"""
        try:
            post = Post.objects.get(pk=post_id)
            
            # Check if user owns the post
            if post.user != request.user:
                return Response({'error': 'You do not have permission to edit this post'}, 
                              status=status.HTTP_403_FORBIDDEN)
            
            post_content = request.data.get('post_content', '').strip()
            
            if not post_content:
                return Response({'error': 'Post content cannot be empty'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            err = validate_user_text(post_content)
            if err:
                return Response(err, status=status.HTTP_400_BAD_REQUEST)

            post.postContent = post_content
            post.save()
            
            serializer = PostSerializer(post, context={'request': request})
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except Post.DoesNotExist:
            return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, post_id):
        """Delete a post"""
        try:
            post = Post.objects.get(pk=post_id)
            
            # Check if user owns the post
            if post.user != request.user:
                return Response({'error': 'You do not have permission to delete this post'}, 
                              status=status.HTTP_403_FORBIDDEN)
            
            post.delete()
            return Response({'message': 'Post deleted successfully'}, status=status.HTTP_200_OK)
            
        except Post.DoesNotExist:
            return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
REACTION_MODELS = {
    'like': Like,
    'love': Love,
    'haha': Haha,
    'sad': Sad,
    'shock': Shock,
}

class PostReactionCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, post_id, reaction_type):
        """
        Create/toggle a reaction for a post with a strict rule:
          - A user can have at most ONE reaction per post (across all reaction types).
          - Tapping the same reaction again removes it.
          - Tapping a different reaction replaces the previous one.
        """
        post = get_object_or_404(Post, pk=post_id)

        if reaction_type not in REACTION_MODELS:
            return Response({"error": "Invalid reaction type"}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user

        model_class = REACTION_MODELS[reaction_type]

        # Detect any existing reactions (and clean duplicates) across ALL reaction types.
        existing_types = []
        for rt, cls in REACTION_MODELS.items():
            qs = cls.objects.filter(user=user, post=post)
            if qs.exists():
                existing_types.append(rt)

        # If user already has this same reaction, toggle it OFF (remove it).
        if reaction_type in existing_types:
            # Remove all rows for this reaction type (dedupe safety)
            model_class.objects.filter(user=user, post=post).delete()
            print(f"Removed {reaction_type} reaction by {user.username} on post {post.id}")
            return Response(
                {"status": "removed", "reaction_type": reaction_type},
                status=status.HTTP_200_OK
            )

        # Otherwise, replace any existing reaction with the new one.
        for rt, cls in REACTION_MODELS.items():
            cls.objects.filter(user=user, post=post).delete()

        model_class.objects.create(user=user, post=post)
        previous_reaction = existing_types[0] if existing_types else None
        print(
            f"Set reaction={reaction_type} by {user.username} on post {post.id} "
            f"(previous={previous_reaction})"
        )

        # Notify the post owner if the reactor is not the owner (only when adding/changing)
        if post.user != user:
            NotificationService.create(
                recipient=post.user,
                sender=user,
                notification_type='reaction',
                message=f"{user.username} reacted to your post",
                metadata={'post_id': post.id, 'reaction_type': reaction_type},
                push_extra={'target_username': post.user.username}
            )

        # 🔔 Notify reactor's friends
        following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
        followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)
        friends_ids = set(following_ids).intersection(set(followers_ids))
        friends_ids.discard(post.user.id)
        friends_ids.discard(user.id)
        for fid in friends_ids:
            friend = User.objects.filter(id=fid).first()
            if friend:
                NotificationService.create(
                    recipient=friend,
                    sender=user,
                    notification_type='reaction',
                    message=f"{user.username} reacted to {post.user.username}'s post.",
                    metadata={'post_id': post.id, 'reaction_type': reaction_type},
                    push_extra={'target_username': post.user.username}
                )

        return Response(
            {"status": "set", "reaction_type": reaction_type, "previous_reaction": previous_reaction},
            status=status.HTTP_201_CREATED
        )



class PostReactionsListView(generics.ListAPIView):
    """
    API view to list users who reacted to a specific post,
    optionally filtered by reaction type.
    """
    permission_classes = [permissions.IsAuthenticatedOrReadOnly] # Allow anyone to see reactions
    serializer_class = UserSerializer # We will serialize the User objects who reacted

    def get_queryset(self):
        post_id = self.kwargs['post_id'] # Get post_id from URL
        reaction_type = self.request.query_params.get('type', 'all') # Get reaction type from query params (e.g., ?type=like)
        
        post = get_object_or_404(Post, pk=post_id) # Get the Post object

        user_ids = set() # Use a set to store unique user IDs

        # Filter by reaction type
        if reaction_type == 'all':
            # If 'all', collect user IDs from all reaction types for this post
            for model_name, model_class in REACTION_MODELS.items():
                user_ids.update(model_class.objects.filter(post=post).values_list('user__id', flat=True))
        elif reaction_type in REACTION_MODELS:
            # If a specific reaction type, get user IDs for that type
            model_class = REACTION_MODELS[reaction_type]
            user_ids.update(model_class.objects.filter(post=post).values_list('user__id', flat=True))
        else:
            # If an invalid reaction type is provided, return an empty queryset
            return User.objects.none()

        # Return User objects based on the collected unique IDs
        # Order by username for consistent display, or add a reaction timestamp for sorting.
        return User.objects.filter(id__in=list(user_ids)).order_by('username')
    
    # Override list method to include total counts for all reaction types in the response
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        
        post_id = self.kwargs['post_id']
        post = get_object_or_404(Post, pk=post_id)
        
        total_counts = {}
        for reaction_type, model_class in REACTION_MODELS.items():
            total_counts[f'{reaction_type}_count'] = model_class.objects.filter(post=post).count()

        return Response({
            'reactors': serializer.data, # List of User objects
            'total_counts': total_counts, # Dictionary of all reaction counts for the post
            'total_all_reactions': sum(total_counts.values()) # Sum of all reactions
        })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
@throttle_classes([ScopedRateThrottle])
def get_users_by_ids(request):
    """
    Returns User objects for comma-separated IDs the requester may view.
    Example: /api/users_by_ids/?ids=1,5,10&context_user_id=42
    """
    from network.utils.user_lookup import filter_allowed_user_ids

    ids_param = request.query_params.get('ids', '')
    if not ids_param:
        return Response([], status=status.HTTP_200_OK)
    
    try:
        user_ids = [int(id_str) for id_str in ids_param.split(',') if id_str.strip()]
    except ValueError:
        return Response({"error": "Invalid ID format. Must be comma-separated integers."}, status=status.HTTP_400_BAD_REQUEST)

    if len(user_ids) > 20:
        return Response(
            {"error": "At most 20 user IDs per request."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    context_user_id = None
    raw_context = request.query_params.get('context_user_id', '').strip()
    if raw_context:
        try:
            context_user_id = int(raw_context)
        except ValueError:
            return Response(
                {"error": "Invalid context_user_id."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    allowed_ids = filter_allowed_user_ids(
        request.user, user_ids, context_user_id=context_user_id
    )
    if not allowed_ids:
        return Response([], status=status.HTTP_200_OK)

    users = User.objects.filter(id__in=allowed_ids)
    serializer = UserSerializer(users, many=True, context={'request': request})
    return Response(serializer.data, status=status.HTTP_200_OK)


get_users_by_ids.throttle_scope = "users_by_ids"


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_by_username(request):
    """
    Returns a User object given a username.
    Example: /api/user_by_username/?username=john_doe
    """
    username = request.query_params.get('username', '').strip()
    if not username:
        return Response({"error": "Username parameter is required."}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(username=username)
        serializer = UserSerializer(user, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
    except User.DoesNotExist:
        return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)


# Reels API Views
REEL_MAX_DURATION_SECONDS = 180  # 3 minutes


class ReelListCreateView(APIView):
    authentication_classes = _POST_CREATE_AUTH
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        """List all reels with pagination (allowed for guests)."""
        viewer = request.user if request.user.is_authenticated else None
        reels = Reel.objects.select_related('user').prefetch_related(
            'reel_likes', 'reel_comments__author'
        ).order_by('-timestamp')
        reels = filter_reels_for_viewer(reels, viewer)

        paginator = CustomPagination()
        page_reels = paginator.paginate_queryset(reels, request)
        
        serializer = ReelSerializer(page_reels, many=True, context={'request': request})
        return paginator.get_paginated_response(serializer.data)

    @transaction.atomic
    def post(self, request):
        """Create a new reel (authenticated only)."""
        # Log request URL so you can see whether frontend is hitting dev or production
        try:
            url = request.build_absolute_uri()
        except Exception:
            url = request.get_raw_uri() if hasattr(request, 'get_raw_uri') else str(request.path)
        logger.info("Reel upload request URL: %s", url)

        if not request.user.is_authenticated:
            return Response({"error": "Authentication required to create a reel."}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            video_file = request.FILES.get('video')
            caption = request.data.get('caption', '').strip()
            duration = request.data.get('duration')  # Duration in seconds (sent from frontend)

            # Validation
            if not video_file:
                return Response(
                    {"error": "Video file is required."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validate duration (max 3 minutes)
            duration_float = None
            if duration:
                try:
                    duration_float = float(duration)
                    if duration_float > REEL_MAX_DURATION_SECONDS:
                        return Response(
                            {"error": f"Video duration cannot exceed 3 minutes ({REEL_MAX_DURATION_SECONDS} seconds)."},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    if duration_float <= 0:
                        return Response(
                            {"error": "Video duration must be greater than 0."},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                except (ValueError, TypeError):
                    return Response(
                        {"error": "Invalid duration value."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            if caption:
                cap_err = validate_user_text(caption)
                if cap_err:
                    return Response(cap_err, status=status.HTTP_400_BAD_REQUEST)

            # Create reel
            reel = Reel.objects.create(
                user=request.user,
                video=video_file,
                caption=caption,
                duration=duration_float
            )

            # HEVC/VP9/etc. -> H.264 for app players; downscale if taller than 720p (see normalize_reel_video_for_playback).
            # Fail-safe: if ffmpeg/ffprobe isn't installed, this is skipped and upload still succeeds.
            try:
                if reel.video and hasattr(reel.video, "path"):
                    normalize_reel_video_for_playback(reel.video.path)
            except Exception:
                # Never fail the upload because of optimization
                pass

            # Auto-generate thumbnail from video for OG and grids (fail-safe: upload still succeeds if this fails).
            try:
                if reel.video and hasattr(reel.video, "path") and os.path.exists(reel.video.path):
                    import tempfile
                    from django.core.files import File
                    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                        tmp_path = tmp.name
                    try:
                        if generate_reel_thumbnail(reel.video.path, tmp_path, at_seconds=1.0):
                            with open(tmp_path, "rb") as f:
                                reel.thumbnail.save(f"reel_{reel.id}_thumb.jpg", File(f), save=True)
                    finally:
                        if os.path.exists(tmp_path):
                            os.unlink(tmp_path)
            except Exception:
                pass

            # Transcode uses mkstemp (0o600); ensure nginx can still read the final file.
            if reel.video and getattr(reel.video, "path", None):
                ensure_media_file_world_readable(reel.video.path)
            if reel.thumbnail and getattr(reel.thumbnail, "path", None):
                ensure_media_file_world_readable(reel.thumbnail.path)

            serializer = ReelSerializer(reel, context={'request': request})
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReelDetailView(RetrieveAPIView):
    queryset = Reel.objects.all()
    serializer_class = ReelSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        accept = (self.request.META.get("HTTP_ACCEPT") or "").lower()
        if "text/html" in accept:
            return [AllowAny()]
        return super().get_permissions()

    def get_queryset(self):
        return (
            Reel.objects.filter(moderation_removed=False)
            .select_related('user')
            .prefetch_related('reel_likes', 'reel_comments__author')
        )

    def retrieve(self, request, *args, **kwargs):
        accept = (request.META.get("HTTP_ACCEPT") or "").lower()
        if "text/html" in accept:
            reel_id = kwargs.get("pk")
            return redirect(f"/reel/{reel_id}")
        instance = self.get_object()
        serializer = self.get_serializer(instance, context={'request': request})
        return Response(serializer.data)


@method_decorator(csrf_exempt, name='dispatch')
class ReelRecordViewView(APIView):
    """Record one view when a user sees a reel. Only the first view per user per reel counts (same user on multiple devices = one view)."""
    permission_classes = [AllowAny]
    authentication_classes = []  # Avoid SessionAuthentication so POST works without CSRF (e.g. from app)

    def post(self, request, reel_id):
        try:
            reel = Reel.objects.get(pk=reel_id)
        except Reel.DoesNotExist:
            return Response({"error": "Reel not found."}, status=status.HTTP_404_NOT_FOUND)
        # Only count view if user is authenticated and this is their first view of this reel
        user = getattr(request, 'user', None)
        if user and user.is_authenticated:
            view_record, created = ReelView.objects.get_or_create(user=user, reel=reel)
            if created:
                Reel.objects.filter(pk=reel_id).update(view_count=F('view_count') + 1)
                reel.refresh_from_db()
        return Response({"view_count": reel.view_count}, status=status.HTTP_200_OK)


@method_decorator(csrf_exempt, name='dispatch')
class ReelRecordShareView(APIView):
    """Record one share when a user taps share. No auth required."""
    permission_classes = [AllowAny]
    authentication_classes = []  # Avoid SessionAuthentication so POST works without CSRF (e.g. from app)

    def post(self, request, reel_id):
        updated = Reel.objects.filter(pk=reel_id).update(share_count=F('share_count') + 1)
        if not updated:
            return Response({"error": "Reel not found."}, status=status.HTTP_404_NOT_FOUND)
        reel = Reel.objects.get(pk=reel_id)
        return Response({"share_count": reel.share_count}, status=status.HTTP_200_OK)


class ReelLikeToggleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, reel_id):
        """Toggle like on a reel"""
        reel = get_object_or_404(Reel, pk=reel_id)
        user = request.user

        like, created = ReelLike.objects.get_or_create(user=user, reel=reel)

        if created:
            # Notify the reel owner if the liker is not the owner
            if reel.user != user:
                NotificationService.create(
                    recipient=reel.user,
                    sender=user,
                    notification_type='like',
                    message=f"{user.username} liked your reel",
                    metadata={'reel_id': reel.id},
                    push_extra={'target_username': reel.user.username}
                )
            # Notify liker's friends
            following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
            followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)
            friends_ids = set(following_ids).intersection(set(followers_ids))
            friends_ids.discard(reel.user.id)
            friends_ids.discard(user.id)
            for fid in friends_ids:
                friend = User.objects.filter(id=fid).first()
                if friend:
                    NotificationService.create(
                        recipient=friend,
                        sender=user,
                        notification_type='like',
                        message=f"{user.username} liked {reel.user.username}'s reel.",
                        metadata={'reel_id': reel.id},
                        push_extra={'target_username': reel.user.username}
                    )
            return Response({"status": "liked", "liked": True}, status=status.HTTP_201_CREATED)
        else:
            like.delete()
            return Response({"status": "unliked", "liked": False}, status=status.HTTP_200_OK)


class ReelCommentListCreateView(ListCreateAPIView):
    serializer_class = ReelCommentSerializer
    pagination_class = None
    filter_backends = [OrderingFilter]
    ordering = ['timestamp']
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        """Return top-level comments for a reel, with replies prefetched"""
        reel_id = self.request.query_params.get('reel_id')
        queryset = ReelComment.objects.filter(parent__isnull=True)

        if reel_id:
            queryset = queryset.filter(reel_id=reel_id)

        queryset = queryset.select_related('author').prefetch_related(
            'replies__author',
            'replies__replies__author',
        ).order_by('-timestamp')

        return queryset.distinct()

    def perform_create(self, serializer):
        """Create a comment and notify the reel owner (+ parent comment author for replies)."""
        comment = serializer.save(author=self.request.user)
        
        # Notify the reel owner if the commenter is not the owner
        user = self.request.user
        reel_owner = comment.reel.user
        if reel_owner != user:
            NotificationService.create(
                recipient=reel_owner,
                sender=user,
                notification_type='comment',
                message=f"{user.username} commented on your reel",
                metadata={'reel_id': comment.reel.id, 'comment_id': comment.id},
                push_extra={'target_username': reel_owner.username}
            )

        # If this is a reply, notify the parent comment author (avoid self + avoid duplicate if same as reel owner)
        parent_comment = getattr(comment, "parent", None)
        if parent_comment and parent_comment.author and parent_comment.author != user and parent_comment.author != reel_owner:
            NotificationService.create(
                recipient=parent_comment.author,
                sender=user,
                notification_type='reply',
                message=f"{user.username} replied to your comment.",
                metadata={
                    'reel_id': comment.reel.id,
                    'comment_id': comment.id,
                    'parent_comment_id': parent_comment.id,
                }
            )

        # Notify commenter's friends
        following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
        followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)
        friends_ids = set(following_ids).intersection(set(followers_ids))
        friends_ids.discard(reel_owner.id)
        friends_ids.discard(user.id)
        for fid in friends_ids:
            friend = User.objects.filter(id=fid).first()
            if friend:
                NotificationService.create(
                    recipient=friend,
                    sender=user,
                    notification_type='comment',
                    message=f"{user.username} commented on {reel_owner.username}'s reel.",
                    metadata={'reel_id': comment.reel.id, 'comment_id': comment.id},
                    push_extra={'target_username': reel_owner.username}
                )


class ReelCommentDetailView(RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a reel comment. Only author can update/delete."""
    serializer_class = ReelCommentSerializer
    queryset = ReelComment.objects.all()
    permission_classes = [IsAuthenticated]

    def perform_update(self, serializer):
        if self.get_object().author != self.request.user:
            raise PermissionDenied("You do not have permission to edit this comment.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.author != self.request.user:
            raise PermissionDenied("You do not have permission to delete this comment.")
        instance.delete()


class UserReelsView(APIView):
    """Get reels by a specific user (for profile page)"""
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        reels = Reel.objects.filter(user=user).select_related('user').prefetch_related(
            'reel_likes', 'reel_comments__author'
        ).order_by('-timestamp')
        reels = filter_reels_for_viewer(reels, request.user)

        paginator = CustomPagination()
        page_reels = paginator.paginate_queryset(reels, request)

        serializer = ReelSerializer(page_reels, many=True, context={'request': request})
        return paginator.get_paginated_response(serializer.data)


class FriendsListView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
        followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)
        friends_ids = set(following_ids).intersection(followers_ids)
        # Sort friends alphabetically by first_name, then last_name, then username
        friends = User.objects.filter(id__in=friends_ids).order_by('first_name', 'last_name', 'username')
        serializer = FriendsSerializer(friends, many=True)
        return Response(serializer.data)


class FriendRequestSendView(APIView):
    """Send a friend request - automatically makes requester follow requested user"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, user_id):
        try:
            requested_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        requester = request.user
        
        # Can't send friend request to yourself
        if requester.id == requested_user.id:
            return Response(
                {"error": "Cannot send friend request to yourself."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if already friends (both follow each other)
        requester_follows = Follow.objects.filter(follower=requester, following=requested_user).exists()
        requested_follows = Follow.objects.filter(follower=requested_user, following=requester).exists()
        
        if requester_follows and requested_follows:
            return Response(
                {"error": "You are already friends with this user."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if there's already a pending request (any status to avoid UNIQUE constraint error)
        existing_request = FriendRequest.objects.filter(
            requester=requester,
            requested=requested_user
        ).first()
        
        if existing_request:
            if existing_request.status == 'pending':
                return Response(
                    {"error": "Friend request already sent."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            elif existing_request.status == 'accepted':
                return Response(
                    {"error": "You are already friends with this user."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            else:
                # If declined, update to pending and create notification
                existing_request.status = 'pending'
                existing_request.save()
                friend_request = existing_request
                # Automatically make requester follow requested user
                Follow.objects.get_or_create(follower=requester, following=requested_user)
                # Create notification for requested user
                NotificationService.create(
                    recipient=requested_user,
                    sender=requester,
                    notification_type='friend_request',
                    message=f"{requester.username} sent you a friend request",
                    metadata={'friend_request_id': friend_request.id, 'user_id': requester.id}
                )
        else:
            # Check if there's a pending request from the other user
            reverse_request = FriendRequest.objects.filter(
                requester=requested_user,
                requested=requester,
                status='pending'
            ).first()
            
            if reverse_request:
                # Auto-accept if the other user already sent a request
                reverse_request.status = 'accepted'
                reverse_request.save()
                
                # Make requester follow requested (if not already)
                if not requester_follows:
                    Follow.objects.get_or_create(follower=requester, following=requested_user)
                
                # Make requested follow requester (if not already)
                if not requested_follows:
                    Follow.objects.get_or_create(follower=requested_user, following=requester)
                
                # Create notification for requester
                NotificationService.create(
                    recipient=requester,
                    sender=requested_user,
                    notification_type='friend_request_accepted',
                    message=f"{requested_user.username} accepted your friend request",
                    metadata={'user_id': requested_user.id}
                )
                
                return Response(
                    {"message": "Friend request accepted automatically.", "status": "accepted"},
                    status=status.HTTP_200_OK
                )
            
            # Create new friend request
            friend_request = FriendRequest.objects.create(
                requester=requester,
                requested=requested_user,
                status='pending'
            )
            
            # Automatically make requester follow requested user
            Follow.objects.get_or_create(follower=requester, following=requested_user)
            
            # Create notification for requested user (only for new requests)
            NotificationService.create(
                recipient=requested_user,
                sender=requester,
                notification_type='friend_request',
                message=f"{requester.username} sent you a friend request",
                metadata={'friend_request_id': friend_request.id, 'user_id': requester.id}
            )
        
        serializer = FriendRequestSerializer(friend_request)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class FriendRequestListView(APIView):
    """Get all friend requests for the current user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        # Get pending requests received by the user
        received_requests = FriendRequest.objects.filter(
            requested=user,
            status='pending'
        ).select_related('requester').order_by('-created_at')
        
        serializer = FriendRequestSerializer(received_requests, many=True)
        return Response(serializer.data)


class FriendRequestAcceptView(APIView):
    """Accept a friend request - automatically makes acceptor follow requester"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, request_id):
        try:
            friend_request = FriendRequest.objects.get(id=request_id, requested=request.user, status='pending')
        except FriendRequest.DoesNotExist:
            return Response(
                {"error": "Friend request not found or already processed."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Accept should NEVER 500 after the status is updated.
        # We treat notification failures as non-fatal so the client doesn't see "error" after success.
        try:
            # Update status
            friend_request.status = 'accepted'
            friend_request.save()

            # Make acceptor (requested) follow requester
            Follow.objects.get_or_create(follower=request.user, following=friend_request.requester)

            # Ensure requester follows acceptor too
            Follow.objects.get_or_create(follower=friend_request.requester, following=request.user)
        except Exception as e:
            # If something truly critical fails before acceptance completes, return a real error.
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Notification is best-effort
        try:
            NotificationService.create(
                recipient=friend_request.requester,
                sender=request.user,
                notification_type='friend_request_accepted',
                message=f"{request.user.username} accepted your friend request",
                metadata={'user_id': request.user.id}
            )
        except Exception:
            pass

        serializer = FriendRequestSerializer(friend_request)
        return Response(serializer.data, status=status.HTTP_200_OK)


class FriendRequestDeclineView(APIView):
    """Decline a friend request"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, request_id):
        try:
            friend_request = FriendRequest.objects.get(id=request_id, requested=request.user, status='pending')
        except FriendRequest.DoesNotExist:
            return Response(
                {"error": "Friend request not found or already processed."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Update status
        friend_request.status = 'declined'
        friend_request.save()
        
        # Remove the follow relationship (requester was following requested)
        Follow.objects.filter(follower=friend_request.requester, following=request.user).delete()
        
        return Response(
            {"message": "Friend request declined."},
            status=status.HTTP_200_OK
        )


class FriendRequestCountView(APIView):
    """Get count of pending friend requests"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        count = FriendRequest.objects.filter(requested=request.user, status='pending').count()
        return Response({"count": count})


class UnfriendView(APIView):
    """Unfriend a user - removes both follow relationships"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, user_id):
        try:
            other_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Remove both follow relationships
        Follow.objects.filter(follower=request.user, following=other_user).delete()
        Follow.objects.filter(follower=other_user, following=request.user).delete()
        
        # Delete any friend requests between them
        FriendRequest.objects.filter(
            models.Q(requester=request.user, requested=other_user) |
            models.Q(requester=other_user, requested=request.user)
        ).delete()
        
        return Response(
            {"message": "Unfriended successfully."},
            status=status.HTTP_200_OK
        )

class SearchFriendsView(APIView):
    """
    API view to search friends for tagging and @ mentions.
    Returns friends first (sorted by relevance), then other users.
    Endpoint: /api/friends/search/?q=<query>
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        query = request.query_params.get('q', '').strip()
        user = request.user
        
        if not query:
            # Return all friends alphabetically (for when @ is pressed with no query)
            following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
            followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)
            friends_ids = set(following_ids).intersection(followers_ids)
            friends = User.objects.filter(id__in=friends_ids).order_by('first_name', 'last_name', 'username')
            serializer = UserSerializer(friends, many=True, context={'request': request})
            return Response({
                'friends': serializer.data,
                'users': [],
                'all': serializer.data,
            }, status=status.HTTP_200_OK)
        
        # Get friends first
        following_ids = Follow.objects.filter(follower=user).values_list('following_id', flat=True)
        followers_ids = Follow.objects.filter(following=user).values_list('follower_id', flat=True)
        friends_ids = set(following_ids).intersection(followers_ids)
        
        # Search friends
        friends_queryset = User.objects.filter(
            id__in=friends_ids
        ).filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        ).distinct().order_by('first_name', 'last_name', 'username')
        
        # Search all users (excluding self)
        all_users_queryset = User.objects.filter(
            ~Q(id=user.id)
        ).filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        ).exclude(id__in=friends_ids).distinct().order_by('first_name', 'last_name', 'username')[:50]
        
        # Combine: friends first, then other users
        serializer_context = {'request': request}
        friends_serializer = UserSerializer(friends_queryset, many=True, context=serializer_context)
        users_serializer = UserSerializer(all_users_queryset, many=True, context=serializer_context)
        
        return Response({
            'friends': friends_serializer.data,
            'users': users_serializer.data,
            'all': friends_serializer.data + users_serializer.data,
        }, status=status.HTTP_200_OK)

class MessagesPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 50

def _request_e2ee(request):
    data = getattr(request, 'data', None) or {}
    flag = str(data.get('is_e2ee') or '').strip().lower()
    ciphertext = (data.get('ciphertext') or '').strip()
    if flag not in ('1', 'true', 'yes') and not ciphertext:
        return None
    return {
        'ciphertext': ciphertext,
        'e2ee_nonce': data.get('e2ee_nonce') or data.get('nonce') or '',
        'attachment_nonce': data.get('attachment_nonce') or '',
        'attachment_meta_cipher': data.get('attachment_meta_cipher') or '',
        'attachment_kind': data.get('attachment_kind') or '',
    }


class ConversationView(APIView):
    permission_classes = [IsAuthenticated]
    pagination_class = MessagesPagination
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, other_user_id):
        try:
            other_user = User.objects.get(id=other_user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        # Check if users are friends (mutual following)
        is_friend = Follow.objects.filter(
            follower=request.user,
            following=other_user
        ).exists() and Follow.objects.filter(
            follower=other_user,
            following=request.user
        ).exists()

        # Find existing conversation
        conversation = Conversation.objects.filter(
            participants=request.user
        ).filter(
            participants=other_user
        ).first()
        
        # If conversation doesn't exist, create one
        if not conversation:
            conversation = Conversation.objects.create(
                status='accepted' if is_friend else 'pending',
                requested_by=request.user
            )
            conversation.participants.add(request.user, other_user)
        
        # Recipients of a request cannot open the thread until they accept.
        # The person who sent the request must still see their own messages.
        if conversation.status != 'accepted':
            is_requester = conversation.requested_by_id == request.user.id
            if conversation.requested_by_id is None:
                is_requester = conversation.messages.filter(sender=request.user).exists()
            if not is_requester:
                return Response(
                    {
                        "error": "This conversation is pending approval",
                        "status": conversation.status,
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )
        
        messages_queryset = (
            Message.objects.filter(conversation=conversation)
            .select_related('sender', 'reply_to', 'reply_to__sender', 'story')
            .prefetch_related('reactions')
            .order_by('-timestamp')
        )
        
        paginator = self.pagination_class()
        paginated_messages = paginator.paginate_queryset(messages_queryset, request)
        
        messages_serializer = MessageSerializer(paginated_messages, many=True, context={'request': request})
        
        paginated_response = paginator.get_paginated_response(messages_serializer.data)

        response_data = paginated_response.data
        response_data['conversation_id'] = conversation.id
        response_data['status'] = conversation.status
        response_data['is_friend'] = is_friend
        
        response_data['results'].reverse()
        
        return Response(response_data)

    def post(self, request, other_user_id):
        """Send a message via HTTP (mobile fallback when WebSocket is unavailable)."""
        try:
            other_user = User.objects.get(id=other_user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        from network.chat_media import request_text, request_upload

        content = request_text(request)
        reply_to = request.data.get('reply_to') or request.data.get('reply_to_id')
        e2ee = _request_e2ee(request)
        try:
            uploaded = request_upload(request)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        if not content and not uploaded and not e2ee:
            return Response({'error': 'Message content is required'}, status=status.HTTP_400_BAD_REQUEST)

        from network.chat_service import (
            broadcast_conversation,
            get_or_create_dm_conversation,
            send_conversation_message,
            serialize_message,
        )

        conversation, is_friend = get_or_create_dm_conversation(request.user, other_user)

        if conversation.status != 'accepted' and conversation.requested_by != request.user:
            return Response(
                {
                    'error': 'This conversation is pending approval',
                    'status': conversation.status,
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            new_message = send_conversation_message(
                conversation,
                request.user,
                content,
                reply_to_id=reply_to,
                uploaded=uploaded,
                e2ee=e2ee,
            )
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionError as e:
            return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)

        serializer = MessageSerializer(new_message, context={'request': request})
        payload = {
            **serializer.data,
            'conversation_id': conversation.id,
            'status': conversation.status,
            'is_friend': is_friend,
        }
        broadcast_conversation(
            conversation.id,
            {'type': 'chat_message', **serialize_message(new_message, request.user, request)},
        )
        return Response(payload, status=status.HTTP_201_CREATED)

class ConversationsListView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            user = request.user
            # Get query parameter to filter by status
            status_filter = request.query_params.get('status', None)  # 'accepted', 'pending', or None for all
            
            # Get all conversations where user is a participant
            conversations = Conversation.objects.filter(participants=user).distinct()
            
            # Filter by status if provided
            if status_filter:
                conversations = conversations.filter(status=status_filter)
            
            # Separate accepted conversations and pending requests
            conversations_data = []
            message_requests = []
            outgoing_requests = []
            
            for conv in conversations:
                try:
                    # Get the other user (not the current user)
                    other_users = conv.participants.exclude(id=user.id)
                    if not other_users.exists():
                        continue
                    
                    other_user = other_users.first()
                    if not other_user:
                        continue
                    
                    # Get last message
                    last_message = conv.messages.order_by('-timestamp').first()
                    
                    # Only include conversations that have messages
                    if not last_message:
                        continue
                    
                    # Get unread count (messages not read by current user)
                    unread_count = conv.messages.filter(
                        is_read=False
                    ).exclude(sender=user).count()
                    
                    # Serialize data
                    other_user_data = UserSerializer(other_user, context={'request': request}).data
                    last_message_data = None
                    try:
                        last_message_data = MessageSerializer(last_message, context={'request': request}).data
                    except Exception as e:
                        print(f"Error serializing last message for conversation {conv.id}: {e}")
                        import traceback
                        traceback.print_exc()
                        # Continue with None, but still add the conversation
                        last_message_data = {
                            'id': last_message.id,
                            'content': last_message.content[:50] if last_message.content else '',
                            'timestamp': last_message.timestamp.isoformat() if last_message.timestamp else None,
                        }
                    
                    conv_data = {
                        'conversation_id': conv.id,
                        'other_user': other_user_data,
                        'last_message': last_message_data,
                        'unread_count': unread_count,
                        'status': conv.status,
                    }
                    
                    # Separate accepted conversations from pending requests
                    if conv.status == 'accepted':
                        conversations_data.append(conv_data)
                    elif conv.status == 'pending':
                        if conv.requested_by_id == user.id:
                            outgoing_requests.append(conv_data)
                        elif conv.requested_by_id and conv.requested_by_id != user.id:
                            message_requests.append(conv_data)
                        else:
                            outgoing_requests.append(conv_data)
                except Exception as e:
                    print(f"Error processing conversation {conv.id}: {e}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            # Sort by last message timestamp (most recent first)
            conversations_data.sort(
                key=lambda x: (
                    x['last_message']['timestamp'] if x.get('last_message') and x['last_message'].get('timestamp')
                    else '1970-01-01T00:00:00Z'
                ),
                reverse=True
            )
            
            message_requests.sort(
                key=lambda x: (
                    x['last_message']['timestamp'] if x.get('last_message') and x['last_message'].get('timestamp')
                    else '1970-01-01T00:00:00Z'
                ),
                reverse=True
            )
            outgoing_requests.sort(
                key=lambda x: (
                    x['last_message']['timestamp'] if x.get('last_message') and x['last_message'].get('timestamp')
                    else '1970-01-01T00:00:00Z'
                ),
                reverse=True
            )
            
            # Return different structures based on status filter
            if status_filter == 'pending':
                return Response(message_requests, status=status.HTTP_200_OK)
            elif status_filter == 'accepted':
                return Response(conversations_data, status=status.HTTP_200_OK)
            else:
                # Return both if no filter
                return Response({
                    'conversations': conversations_data,
                    'message_requests': message_requests,
                    'outgoing_requests': outgoing_requests,
                }, status=status.HTTP_200_OK)
        except Exception as e:
            print(f"Error in ConversationsListView: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {'error': 'Failed to fetch conversations', 'detail': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


def _conversation_for_participant(conversation_id, user):
    """Return conversation only if user is a participant (avoids ID enumeration)."""
    from network.models import Conversation
    return Conversation.objects.filter(pk=conversation_id, participants=user).first()


class MessageRequestAcceptView(APIView):
    """Accept a message request"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, conversation_id):
        try:
            conversation = _conversation_for_participant(conversation_id, request.user)
            if not conversation:
                return Response({'error': 'Conversation not found'}, status=status.HTTP_404_NOT_FOUND)
            
            if conversation.requested_by == request.user:
                return Response({'error': 'You cannot accept your own request'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            if conversation.status != 'pending':
                return Response({'error': 'This conversation is not pending'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            # Accept the conversation
            conversation.status = 'accepted'
            conversation.save()
            
            # Get the requester
            requester = conversation.requested_by
            
            # Send notification to requester
            if requester:
                NotificationService.create(
                    recipient=requester,
                    sender=request.user,
                    notification_type='msg_request_accepted',
                    message=f"{request.user.username} accepted your message request",
                    metadata={'conversation_id': conversation.id}
                )
            
            return Response({
                'status': 'accepted',
                'conversation_id': conversation.id
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MessageRequestRejectView(APIView):
    """Reject/Decline a message request (delete conversation)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, conversation_id):
        try:
            conversation = _conversation_for_participant(conversation_id, request.user)
            if not conversation:
                return Response({'error': 'Conversation not found'}, status=status.HTTP_404_NOT_FOUND)
            
            if conversation.requested_by == request.user:
                return Response({'error': 'You cannot reject your own request'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            if conversation.status != 'pending':
                return Response({'error': 'This conversation is not pending'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            # Delete the conversation and all messages
            conversation.delete()
            
            return Response({
                'status': 'rejected',
                'message': 'Message request declined and conversation deleted'
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({'error': 'Conversation not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    
class MessageDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, message_id):
        from network.chat_service import edit_conversation_message, message_for_participant

        message = message_for_participant(message_id, request.user)
        if not message:
            return Response({'error': 'Message not found'}, status=status.HTTP_404_NOT_FOUND)
        content = request.data.get('content') or request.data.get('message')
        e2ee = _request_e2ee(request)
        try:
            message = edit_conversation_message(request.user, message, content, e2ee=e2ee)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionError as e:
            return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        from network.chat_service import broadcast_conversation, serialize_message
        data = MessageSerializer(message, context={'request': request}).data
        broadcast_conversation(
            message.conversation_id,
            {'type': 'message_edited', **serialize_message(message, request.user)},
        )
        return Response(data)

    def delete(self, request, message_id):
        from network.chat_service import delete_conversation_message, message_for_participant

        message = message_for_participant(message_id, request.user)
        if not message:
            return Response({'error': 'Message not found'}, status=status.HTTP_404_NOT_FOUND)
        try:
            message = delete_conversation_message(request.user, message)
        except PermissionError as e:
            return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        from network.chat_service import broadcast_conversation, serialize_message
        data = MessageSerializer(message, context={'request': request}).data
        broadcast_conversation(
            message.conversation_id,
            {'type': 'message_deleted', **serialize_message(message, request.user)},
        )
        return Response(data)


class MessageReactView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, message_id):
        from network.chat_service import message_for_participant, react_to_message, serialize_message

        message = message_for_participant(message_id, request.user)
        if not message:
            return Response({'error': 'Message not found'}, status=status.HTTP_404_NOT_FOUND)
        reaction_type = request.data.get('type') or request.data.get('reaction_type')
        try:
            message, my_reaction, status_name = react_to_message(request.user, message, reaction_type)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionError as e:
            return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        payload = serialize_message(message, request.user)
        payload['status'] = status_name
        payload['my_reaction'] = my_reaction
        from network.chat_service import broadcast_conversation
        broadcast_conversation(
            message.conversation_id,
            {
                'type': 'message_reaction',
                **payload,
                'actor_id': request.user.id,
            },
        )
        return Response(payload)


class UserProfileUpdateView(generics.RetrieveUpdateAPIView):
    """
    GET: Retrieve the current authenticated user's profile data.
    PUT/PATCH: Update the authenticated user's profile data.
    """
    serializer_class = EditProfileSerializer
    permission_classes = [IsAuthenticated]

    # Override get_object to ensure only the currently logged-in user's profile is returned/updated
    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    """
    API endpoint to change user password.
    Requires old_password, new_password, and confirm_password.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        confirm_password = request.data.get('confirm_password')

        if not old_password or not new_password or not confirm_password:
            return Response(
                {'error': 'All password fields are required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_password != confirm_password:
            return Response(
                {'error': 'New passwords do not match'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(new_password) < 8:
            return Response(
                {'error': 'Password must be at least 8 characters long'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check old password
        if not request.user.check_password(old_password):
            return Response(
                {'error': 'Current password is incorrect'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Set new password
        request.user.set_password(new_password)
        request.user.save()

        return Response(
            {'message': 'Password changed successfully'},
            status=status.HTTP_200_OK
        )


class RegisterAPIView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def create(self, request, *args, **kwargs):
        from network.captcha import turnstile_required, verify_turnstile_token

        if turnstile_required():
            token = (
                request.data.get("captcha_token")
                or request.data.get("cf-turnstile-response")
                or ""
            )
            ok, err = verify_turnstile_token(
                token,
                remote_ip=request.META.get("REMOTE_ADDR"),
            )
            if not ok:
                return Response(
                    {
                        "message": err,
                        "errors": {"captcha_token": [err]},
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "message": "Please fix the errors below.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(
            {
                "message": "Registration successful! Please check your email to verify your account.",
                "email": user.email,
            },
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    def perform_create(self, serializer):
        user = serializer.save(is_active=False)

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        verify_url = f"{settings.FRONTEND_URL}/api/verify-email/{uid}/{token}/"
        EmailService.send_verification_email(user, verify_url)

        return user


class VerifyEmailAPIView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None

        # Check if request accepts HTML (browser request)
        accepts_html = 'text/html' in request.META.get('HTTP_ACCEPT', '')
        
        if user and default_token_generator.check_token(user, token):
            was_active = user.is_active
            user.is_active = True
            user.save(update_fields=["is_active"])
            if not was_active:
                try:
                    EmailService.send_welcome_email(user)
                except Exception:
                    import logging
                    logging.getLogger(__name__).exception("Welcome email failed for user %s", user.pk)
            
            # If browser request, render HTML template
            if accepts_html:
                from django.shortcuts import render
                return render(request, 'emails/verification_success.html', {
                    'success': True,
                    'error_message': None,
                })
            
            # Otherwise return JSON for API clients
            return Response({"message": "Email verified successfully!"})
        else:
            # If browser request, render HTML error template
            if accepts_html:
                from django.shortcuts import render
                return render(request, 'emails/verification_success.html', {
                    'success': False,
                    'error_message': 'Invalid or expired verification link.',
                }, status=400)
            
            # Otherwise return JSON for API clients
            return Response({"error": "Invalid or expired verification link."}, status=400)

        
def get_csrf_token(request):
    csrf_token = get_token(request)
    return JsonResponse({'csrf_token': csrf_token})

class LoginView(ObtainAuthToken):
    """Allow login with username or email; resolve email to username before auth."""

    # Phones still send the session that was cancelled. Token authentication
    # rejects that before the password is checked, so ignore it here.
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        data = request.data.copy() if hasattr(request.data, 'copy') else dict(request.data)
        login_value = (data.get('username') or '').strip()
        password = data.get('password') or ''
        # Clear message when credentials are correct but account is paused ("take a break")
        if login_value and password:
            user_lookup = None
            if '@' in login_value:
                user_lookup = User.objects.filter(email__iexact=login_value).first()
            if user_lookup is None:
                user_lookup = User.objects.filter(username__iexact=login_value).first()
            if (
                user_lookup
                and user_lookup.check_password(password)
                and not user_lookup.is_active
            ):
                if user_lookup.last_login:
                    return Response(
                        {
                            "detail": "Your account is on a break. Use Reactivate account on the login screen to return.",
                            "code": "account_paused",
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )
                return Response(
                    {
                        "detail": "Please verify your email before signing in. Check your inbox for the 1448 verification link.",
                        "code": "email_unverified",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )
        if login_value and '@' in login_value:
            try:
                user_by_email = User.objects.get(email__iexact=login_value)
                data['username'] = user_by_email.username
            except User.DoesNotExist:
                pass  # Let the serializer fail with invalid credentials
        serializer = self.serializer_class(data=data, context={'request': request})
        try:
            serializer.is_valid(raise_exception=True)
        except Exception:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = serializer.validated_data['user']

        login(request, user)
        token, created = Token.objects.get_or_create(user=user)
        user_serializer = UserSerializer(user, context={"request": request})

        return Response(
            {
                "token": token.key,
                "user_data": augment_user_api_dict(user_serializer.data, user),
            },
            status=status.HTTP_200_OK,
        )
    
class SavePushTokenView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        expo_token = request.data.get('token')
        if not expo_token:
            return Response({'error': 'Missing token'}, status=400)

        # Ensure token is assigned to the current user
        DeviceToken.objects.update_or_create(
            token=expo_token,
            defaults={'user': request.user}
        )

        return Response({'message': 'Token saved successfully'})




class NotificationPagination(LimitOffsetPagination):
    default_limit = 10
    max_limit = 50

class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(
            recipient=request.user
        ).order_by('-created_at')
        
        paginator = NotificationPagination()
        result_page = paginator.paginate_queryset(notifications, request)
        
        # Check if result_page is None (no pagination applied)
        if result_page is not None:
            serializer = NotificationSerializer(result_page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        # Fallback if no pagination
        serializer = NotificationSerializer(notifications, many=True)
        return Response(serializer.data)

@api_view(['POST'])
def mark_notification_read(request, notification_id):
    try:
        notification = Notification.objects.get(id=notification_id, recipient=request.user)
        notification.is_read = True
        notification.save()
        return Response({'success': True}, status=status.HTTP_200_OK)
    except Notification.DoesNotExist:
        return Response({'error': 'Notification not found'}, status=status.HTTP_404_NOT_FOUND)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        expo_token = request.data.get('token')  # front-end must send the token
        if expo_token:
            DeviceToken.objects.filter(user=request.user, token=expo_token).delete()
        
        logout(request)
        return Response({'message': 'Logged out successfully'})

@method_decorator(csrf_exempt, name='dispatch')
class CustomPasswordResetView(APIView):
    """JSON password reset for mobile and web clients (no CSRF/session required)."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        email = (request.data.get("email") or "").strip()
        if not email:
            return Response({"detail": "Email is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Accept either the account email or username. Login supports both,
        # and accepting both here avoids a misleading reset failure.
        users = User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).distinct()
        if not users.exists():
            return Response({"detail": "Invalid email address."}, status=status.HTTP_400_BAD_REQUEST)

        domain = get_current_site(request).domain
        for user in users:
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            reset_link = f"https://{domain}/reset/{uid}/{token}/"
            try:
                EmailService.send_password_reset_email(user, reset_link)
            except Exception:
                return Response(
                    {"detail": "We could not send the reset email right now. Please try again later."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

        return Response({"detail": "Password reset email sent."}, status=status.HTTP_200_OK)


class FeedbackListCreateView(generics.ListCreateAPIView):
    queryset = Feedback.objects.all()
    serializer_class = FeedbackSerializer

@api_view(['POST'])
def submit_feedback(request):
    serializer = FeedbackSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

def feedback_template_view(request):
    feedbacks = Feedback.objects.all()
    return render(request, 'feedback/feedback_list.html', {'feedbacks': feedbacks})

class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'registration/password_reset_done.html'


class CustomPasswordResetCompleteView(TemplateView):
    template_name = 'registration/password_reset_complete.html'


@api_view(['GET'])
@permission_classes([])  # Public endpoint, no authentication required
def get_app_version(request):
    """
    Returns the latest mobile app versions for update checking.
    The mobile app uses this endpoint to prompt users when a new Play Store / App Store build exists.

    NOTE: You cannot silently install new Play Store builds. You can only prompt users to update
    (or they must enable auto-update in the Play Store). For silent JS/asset updates, use expo-updates.
    """
    from django.conf import settings

    return Response(
        {
            "android": {
                "package_name": "com.app.suqsphere",
                "latest_version": getattr(settings, "ANDROID_LATEST_VERSION_NAME", "1.0.0"),
                "latest_version_code": int(getattr(settings, "ANDROID_LATEST_VERSION_CODE", 1)),
                "min_supported_version_code": int(getattr(settings, "ANDROID_MIN_SUPPORTED_VERSION_CODE", 1)),
                "store_url": "market://details?id=com.app.suqsphere",
                "store_url_web": "https://play.google.com/store/apps/details?id=com.app.suqsphere",
            },
            "ios": {
                "bundle_id": "com.suqsphere.app",
                "latest_version": getattr(settings, "IOS_LATEST_VERSION_NAME", "1.0.0"),
                "latest_build_number": int(getattr(settings, "IOS_LATEST_BUILD_NUMBER", 1)),
                "min_supported_build_number": int(getattr(settings, "IOS_MIN_SUPPORTED_BUILD_NUMBER", 1)),
            },
            # Legacy keys (for older clients)
            "platform": "android",
            "latest_version": getattr(settings, "ANDROID_LATEST_VERSION_NAME", "1.0.0"),
            "version": getattr(settings, "ANDROID_LATEST_VERSION_NAME", "1.0.0"),
            "update_required": False,
        },
        status=status.HTTP_200_OK,
    )