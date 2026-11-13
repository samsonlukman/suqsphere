from django.db.models import F, ExpressionWrapper, DateTimeField, Value
from datetime import datetime
from django.db.models.functions import Coalesce
import json
import os
from django.conf import settings
from django.core import serializers
from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.http import HttpResponseForbidden, HttpResponseBadRequest, HttpResponse, FileResponse, Http404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import HttpResponseRedirect
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.views.generic import TemplateView
from django.urls import reverse, reverse_lazy
from django.core.paginator import Paginator
import json, time, asyncio
from django.db.models import Q
from django.http import Http404
from django.contrib import messages
from django.http import JsonResponse
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from .models import *
from django.db.models import Count
from django.shortcuts import redirect, render, get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from network.middleware.csrf_cookie import origin_ok
from django.contrib.auth.views import PasswordResetView
from django.shortcuts import redirect
from django.contrib.auth.views import (
    PasswordResetView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
)
from .forms import GroupForm, LibraryDocumentForm, VideoForm, RegistrationForm
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from network.notifications.service import NotificationService

def index(request):
    """This is the index page - supports both Friends and All Posts feeds"""
    if not request.user.is_authenticated:
        return HttpResponseRedirect(reverse('network_login'))
    
    user = User.objects.get(pk=request.user.id)
    feed_type = request.GET.get('feed', 'friends')  # 'friends' or 'all'
    
    # Get users followed by the current user
    following = Follow.objects.filter(follower=user).values_list('following', flat=True)
    # Get users who are following the current user
    followers = Follow.objects.filter(following=user).values_list('follower', flat=True)
    # Friends (mutual follows)
    friends = set(following).intersection(followers)
    
    # Get posts based on feed type
    if feed_type == 'friends':
        # Posts from friends only (matching mobile app Feed.js)
        post = Post.objects.filter(user__in=friends).order_by('-pinned', '-timestamp')
    else:
        # All posts (matching mobile app RandomPosts.js)
        post = Post.objects.all().order_by('-pinned', '-timestamp')
    
    # Pagination for initial load (JavaScript will handle endless scroll)
    paginator = Paginator(post, 10)
    page_number = request.GET.get('page', 1)
    page_post = paginator.get_page(page_number)
    
    # Get user info
    profile_pics = user.profile_pics
    following_count = Follow.objects.filter(follower=user).count()
    follower_count = Follow.objects.filter(following=user).count()
    
    # Get recent 3 followers for left sidebar
    recent_followers = User.objects.filter(
        id__in=followers
    ).order_by('-id')[:3]
    
    # Get top posts by likes for left sidebar
    top_posts = Post.objects.annotate(
        total_likes=Count('post_like') + Count('postLove') + Count('postHaha') + Count('postSad') + Count('postShock')
    ).order_by('-total_likes')[:3]
    
    # Get random products for product slider (5 products) - prefetch images for performance
    import random
    all_products = list(Product.objects.filter(is_active=True, is_sold_out=False).prefetch_related('images'))
    random_products = random.sample(all_products, min(5, len(all_products))) if all_products else []

    
    return render(request, "network/index.html", {
        "page_post": page_post,
        "feed_type": feed_type,
        "user": user,
        "profile_pics": profile_pics,
        "following_count": following_count,
        "follower_count": follower_count,
        "has_next_page": page_post.has_next(),
        "next_page_url": f"?page={page_post.next_page_number()}" if page_post.has_next() else None,
        "recent_followers": recent_followers,
        "top_posts": top_posts,
        "random_products": random_products,
    })

def myfollowing(request):
    if not request.user.is_authenticated:
        return HttpResponseRedirect(reverse('network_login'))
    user = User.objects.get(pk=request.user.id)

    # Get users followed by the current user
    following = Follow.objects.filter(follower=user).values_list('following', flat=True)

    # Get users who are following the current user
    followers = Follow.objects.filter(following=user).values_list('follower', flat=True)

    following_only = User.objects.filter(id__in=followers).exclude(id__in=following)

    return render(request, "network/myfollowing.html", {"following_only": following_only})

@login_required
def share_post(request):
    if request.method == "POST":
        sharer_id = request.user.id
        try:
            data = json.loads(request.body)  # Parse JSON data from the request body
            post_id = data.get("post_id")
            friend_id = data.get("friendID")
            post = Post.objects.get(id=post_id)
            sharer = User.objects.get(id=sharer_id)
            shared_to = User.objects.get(id=friend_id)
            
            # Create a SharePost instance with the current timestamp
            share = SharePost(sharer=sharer, shared_post=post, shared_to=shared_to, timestamp=timezone.now())
            share.save()
            
            return JsonResponse({"message": "Post shared successfully!"})
        except Exception as e:
            print("Error:", e)
            return JsonResponse({"error": "Error sharing post."}, status=400)


@login_required
def group_share(request):
    if request.method == "POST":
        sharer_id = request.user.id
        try:
            data = json.loads(request.body)  # Parse JSON data from the request body
            post_id = data.get("post_id")
            group_id = data.get("groupID")
            post = Post.objects.get(id=post_id)
            sharer = User.objects.get(id=sharer_id)
            shared_to = Group.objects.get(id=group_id)
            
            # Create a SharePost instance with the current timestamp
            share = GroupShare(sharer=sharer, shared_post=post, shared_to=shared_to, timestamp=timezone.now())
            share.save()
            
            return JsonResponse({"message": "Post shared successfully!"})
        except Exception as e:
            print("Error:", e)
            return JsonResponse({"error": "Error sharing post."}, status=400)        
        

def load_posts(request):
    ...
    """
    start = int(request.GET.get("start") or 0)
    end = int(request.GET.get("end") or (start + 9))

    # Retrieve posts and related images from the database
    posts = Post.objects.select_related("user").prefetch_related("post_images").order_by("-id")[start:end]
    
    post_data = []
    for post in posts:
        user = post.user
        user_data = {
            "user": user.id,
            "username": user.username,
            "profile_pic": user.profile_pics.url if user.profile_pics else None,
            "first_name": user.first_name,
            "last_name": user.last_name,
            # Add more user attributes as needed
        }
        
        images_data = []
        for image in post.post_images.all():
            images_data.append(image.post_image.url)
        
        post_data.append({
            "scrollContent": post.postContent,
            "scrollUser": user_data,
            "scrollTimestamp": post.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "scrollImages": images_data,  # List of image URLs
            "scrollPostId": post.id,
            # Add more post attributes as needed
        })
    
    time.sleep(1)  # Introducing a delay for demonstration purposes (remove in production)
    
    #return JsonResponse({
        #"posts": post_data,
    #})"""

def group_load_posts(request):
    start = int(request.GET.get("start") or 0)
    end = int(request.GET.get("end") or (start + 9))

    # Retrieve posts and related images from the database
    posts = GroupPost.objects.select_related("user").prefetch_related("group_post_images").order_by("-id")[start:end]
    
    post_data = []
    for post in posts:
        user = post.user
        user_data = {
            "user": user.id,
            "username": user.username,
            "profile_pic": user.profile_pics.url if user.profile_pics else None,
            "first_name": user.first_name,
            "last_name": user.last_name,
            # Add more user attributes as needed
        }
        
        images_data = []
        for image in post.group_post_images.all():
            images_data.append(image.post_image.url)  # Use 'post_image' instead of 'group_post_images'
        
        post_data.append({
            "scrollContent": post.postContent,
            "scrollUser": user_data,
            "scrollTimestamp": post.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "scrollImages": images_data,  # List of image URLs
            "scrollPostId": post.id,
            # Add more post attributes as needed
        })
    
    time.sleep(1)  # Introducing a delay for demonstration purposes (remove in production)
    
    return JsonResponse({
        "posts": post_data,
    })

@login_required
def all_groups(request):
    user = request.user
    groups_not_belonged = Group.objects.exclude(members=user)
    return render(request, 'network/not_belonged_groups.html', {'groups_not_belonged': groups_not_belonged})

@login_required
def search(request):
    query = request.GET.get('q')
    if query:
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        ).distinct()

        posts = Post.objects.filter(
            Q(postContent__icontains=query) |
            Q(user__username__icontains=query) |
            Q(postComment__message__icontains=query)
        ).distinct()

        groups = Group.objects.filter(
            Q(name__icontains=query)
        ).distinct()

        group_posts = GroupPost.objects.filter(
            Q(postContent__icontains=query) |
            Q(user__username__icontains=query)
        )

        forum_posts = ForumTopic.objects.filter(
            Q(title__icontains=query) |
            Q(creator__username__icontains=query)
        )

        announcements = Announcement.objects.filter(
            Q(title__icontains=query) |
            Q(content__icontains=query) |
            Q(poster__username__icontains=query)
        )

        library_documents = LibraryDocument.objects.filter(
            Q(title__icontains=query) |
            Q(uploader__username__icontains=query)
        )

        library_videos = Video.objects.filter(
            Q(title__icontains=query) |
            Q(uploader__username__icontains=query)
        )

        context = {
            'posts': posts,
            'group_posts': group_posts,
            'forum_posts': forum_posts,
            'announcements': announcements,
            'library_documents': library_documents,
            'query': query,
            'users': users,
            'groups': groups,
            'videos': library_videos, 
        }

        return render(request, "network/search_results.html", context)
    else:
        return render(request, "network/search_results.html")


def my_groups_view(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user
    groups = Group.objects.filter(creator=user)
    return render(request, 'network/my_groups.html', {'groups': groups})

def joined_groups_view(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user
    groups = Group.objects.filter(members=user)
    return render(request, 'network/joined_groups.html', {'groups': groups})

def delete_post(request, post_id):
    try:
        post = Post.objects.get(id=post_id)
        post.delete()
        return JsonResponse({'success': True})
    except Post.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Post not found'})
    

def delete_comment(request, comment_id):
    try:
        comment = Comment.objects.get(id=comment_id)
        comment.delete()
        return JsonResponse({'success': True})
    except Comment.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Comment not found'})
    
def delete_group_post_comment(request, group_comment_id):
    try:
        comment = get_object_or_404(GroupComment, id=group_comment_id)
        comment.delete()
        return JsonResponse({'success': True})
    except GroupComment.DoesNotExist:
        return JsonResponse({'success': False})

def delete_group_post(request, group_post_id):
    try:
        post = GroupPost.objects.get(id=group_post_id)
        post.delete()
        return JsonResponse({'success': True})
    except GroupPost.DoesNotExist:
        return JsonResponse({'success': False})



def delete_group_view(request, group_id):
    group = get_object_or_404(Group, id=group_id)
    if request.method == 'POST' and request.user == group.creator:
        group.delete()
    return redirect('my_groups')

def exit_group_view(request, group_id):
    group = get_object_or_404(Group, id=group_id)
    if request.method == 'POST' and request.user in group.members.all():
        group.members.remove(request.user)
    return redirect('joined_groups')

def create_group(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == 'POST':
        form = GroupForm(request.POST)
        if form.is_valid():
            group = form.save(commit=False)
            group.creator = request.user
            group.save()

            # Automatically add the creator to the members field
            group.members.add(request.user)

            return redirect('group_detail', group_id=group.pk)
    else:
        form = GroupForm()
    
    return render(request, 'network/create_group.html', {'form': form})


def join_group(request, group_id):
    # Shared links are GET. Logged-out visitors used to get the error page
    # ("something went wrong"), which is what people saw instead of the app.
    if request.method != 'POST' or not request.user.is_authenticated:
        return group_join_link(request, group_id)
    group = get_object_or_404(Group, pk=group_id)
    user = request.user
    group.members.add(request.user)
    
    # Add a welcome message to the user's session
    welcome_message = "Welcome to the group!"
    messages.success(request, welcome_message)
    
    # Redirect to the group detail page
    return redirect('group_detail', group_id=group.pk)

@login_required
def group_newPost(request, group_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == "POST":
        group_id = request.POST.get("group_id")  # Assuming the group_id is passed as a form field in the request
        group = get_object_or_404(Group, pk=group_id)
        post = request.POST["post_content"]
        post_image = request.FILES.get("post_image")
        user = User.objects.get(pk=request.user.id)

        # Assign the group to the new GroupPost instance
        postContent = GroupPost(group=group, postContent=post, user=user, post_image=post_image)
        postContent.save()
        context = {
            "postContent": postContent,
        }

        return render(request, "network/group_detail.html", context)

    return render(request, "network/group_newPost.html")


    
def group_detail(request, group_id):
    # Public group URLs open the app. The old web page 404'd or showed an error
    # once the link left WhatsApp and landed in the browser.
    return group_join_link(request, group_id)



@login_required
def group_newPost(request, group_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    
    group = Group.objects.get(pk=group_id)  # Get the group instance
    if request.method == "POST":
        post_content = request.POST["post_content"]
        post_images = request.FILES.getlist("post_image[]")
        user = User.objects.get(pk=request.user.id)
        
        # Create the GroupPost instance with content, user, and group
        post = GroupPost.objects.create(postContent=post_content, user=user, group=group)
        
        # Create the GroupPostImage instances for each image
        for image in post_images:
            GroupPostImage.objects.create(postContent=post, post_image=image)
        return redirect('group_detail', group_id=group_id)  # Redirect to the group detail page

    context = {
        'group_id': group_id,
    }
    
    return render(request, "network/group_newPost.html", context)



@login_required
def group_addComment(request, post_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == 'POST':
        message = request.POST.get('newComment')
        if not message.strip():
            messages.error(request, "Comment cannot be empty.")
        else:
            post = get_object_or_404(GroupPost, id=post_id)
            author = request.user
            comment = GroupComment.objects.create(author=author, post=post, message=message)
            group_id = post.group.id  # Store the group ID
            return redirect('group_detail', group_id=group_id)  # Redirect to the group detail page

    # If the request method is not POST or the message is empty, redirect to the same page
    return redirect('group_detail', group_id=post_id)

@login_required
def group_post_content(request, post_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    post = GroupPost.objects.get(pk=post_id)
    allComments = GroupComment.objects.filter(post=post)
    user = request.user
    
    

    return render(request, "network/group_post_content.html", {
        "posts": post,
        "allComments": allComments,
        
    })

from django.core.exceptions import ObjectDoesNotExist
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
def post_add_or_remove_reaction(request, post_id, reaction_type):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "User not authenticated"}, status=401)

    post = get_object_or_404(Post, id=post_id)
    user = request.user

    if request.method == 'POST':
        try:
            # Define the mapping for reaction models
            reaction_model = {
                'love': Love,
                'haha': Haha,
                'like': Like,
                'shock': Shock,
                'sad': Sad,
            }[reaction_type]

            # Check if the user already reacted to the post with this reaction
            try:
                existing_reaction = reaction_model.objects.get(post=post, user=user)
                # If the same reaction is clicked, remove it
                existing_reaction.delete()
                success = False
            except ObjectDoesNotExist:
                # Remove any other reaction by this user for this post
                Love.objects.filter(post=post, user=user).delete()
                Haha.objects.filter(post=post, user=user).delete()
                Like.objects.filter(post=post, user=user).delete()
                Shock.objects.filter(post=post, user=user).delete()
                Sad.objects.filter(post=post, user=user).delete()

                # Create the new reaction
                reaction_model.objects.create(post=post, user=user)
                success = True

                # Send notification only when adding a new reaction AND if the reactor is not the post owner
                if post.user != user:
                    try:
                        # Create reaction notification
                        NotificationService.create(
                            recipient=post.user,
                            sender=user,
                            notification_type='reaction',
                            message=f"{user.username} reacted to your post",
                            metadata={
                                'post_id': post.id, 
                                'reaction_type': reaction_type
                            }
                        )
                        print(f"Reaction notification sent to {post.user.username}")
                    except Exception as e:
                        print(f"Failed to create notification: {e}")
                        # Don't fail the whole request if notification fails

            # Update the post instance to reflect the new counts
            post.refresh_from_db()

            # Calculate the total count of all reactions
            total_count = (
                post.postLove.count() +
                post.postHaha.count() +
                post.post_like.count() +
                post.postShock.count() +
                post.postSad.count()
            )

            # Send the updated counts to the client
            data = {
                'post_love': post.postLove.count(),
                'post_haha': post.postHaha.count(),
                'post_like': post.post_like.count(),
                'post_shock': post.postShock.count(),
                'post_sad': post.postSad.count(),
                'total_count': total_count,
                'success': success,
                'post_id': post.id
            }

            return JsonResponse({"data": data})

        except KeyError:
            return JsonResponse({"error": "Invalid reaction type"}, status=400)

    return JsonResponse({"error": "Invalid request method"}, status=400)







def group_add_or_remove_reaction(request, post_id, reaction_type):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    post = get_object_or_404(GroupPost, id=post_id)
    user = request.user

    if request.method == 'POST':
        try:
            # Get the corresponding ReactionModel based on reaction_type
            reaction_model = {
                'love': GroupLove,
                'haha': GroupHaha,
                'like': GroupLike,
                'shock': GroupShock,
                'sad': GroupSad,
            }[reaction_type]

            # Try to get the existing reaction for the user and post
            reaction = reaction_model.objects.get(post=post, user=user)

            # Reaction exists, delete it
            reaction.delete()
            success = False
        except ObjectDoesNotExist:
            # Reaction does not exist, create it
            reaction = reaction_model.objects.create(post=post, user=user)
            success = True

        # Update the post instance to reflect the new counts
        post.refresh_from_db()

        # Calculate the total count of all reactions
        total_count = (
            post.group_postLove.count() +
            post.group_postHaha.count() +
            post.group_post_like.count() +
            post.group_postShock.count() +
            post.group_postSad.count()
        )

        # Send the updated counts to the client
        data = {
            'post_love': post.group_postLove.count(),
            'post_haha': post.group_postHaha.count(),
            'post_like': post.group_post_like.count(),
            'post_shock': post.group_postShock.count(),
            'post_sad': post.group_postSad.count(),
            'total_count': total_count,
            'success': success,
            'post_id': post.id
        }

        return JsonResponse({"data": data})

    return JsonResponse({"error": "Invalid request method"}, status=400)




@login_required
def upload_document(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == 'POST':
        form = LibraryDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.uploader = request.user
            document.save()
            return redirect('general_library')
    else:
        form = LibraryDocumentForm()

    return render(request, 'network/general_library.html', {'doc_form': form})

@login_required
def upload_video(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == 'POST':
        form = VideoForm(request.POST, request.FILES)
        if form.is_valid():
            video = form.save(commit=False)
            video.uploader = request.user
            video.save()
            return redirect('general_library')
    else:
        form = VideoForm()

    return render(request, 'network/general_library.html', {'vid_form': form})



def general_library(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    documents = LibraryDocument.objects.all()
    videos = Video.objects.all()
    categories = LibraryCategory.objects.all()
    return render(request, 'network/general_library.html', {
        'documents': documents,
        'videos': videos,
        'categories': categories,
    })

def category_detail(request, category_name):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    documents = LibraryDocument.objects.filter(category__categoryName=category_name)
    videos = Video.objects.filter(category__categoryName=category_name)
    return render(request, 'network/category_detail.html', {
        'documents': documents,
        'videos': videos,
        'category_name': category_name,
    })

def add_to_favorites(request, item_id, item_type):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    user = request.user

    if item_type == 'document':
        item = get_object_or_404(LibraryDocument, pk=item_id)
        FavoriteDocument.objects.get_or_create(user=user, document=item)
    elif item_type == 'video':
        item = get_object_or_404(Video, pk=item_id)
        FavoriteVideo.objects.get_or_create(user=user, video=item)

    return redirect('my_library')

def my_library(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    user = request.user
    favorite_documents = FavoriteDocument.objects.filter(user=user)
    favorite_videos = FavoriteVideo.objects.filter(user=user)
    return render(request, 'network/my_library.html', {
        'favorite_documents': favorite_documents,
        'favorite_videos': favorite_videos,
    })

def view_document(request, document_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    
    document = get_object_or_404(LibraryDocument, pk=document_id)
    user_ip = request.META.get('REMOTE_ADDR')  # Get user's IP address

    # Check if the IP address has already viewed the video
    if user_ip not in document.viewers_ip:
        document.views += 1
        document.viewers_ip += f"{user_ip}\n"  # Store the IP address
        document.save()
    
    return redirect(document.file.url)

def view_video(request, video_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    
    video = get_object_or_404(Video, pk=video_id)
    user_ip = request.META.get('REMOTE_ADDR')  # Get user's IP address

    # Check if the IP address has already viewed the video
    if user_ip not in video.viewers_ip:
        video.views += 1
        video.viewers_ip += f"{user_ip}\n"  # Store the IP address
        video.save()
    
    return redirect(video.file.url)




@login_required
def forum(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    
    topic_list = ForumTopic.objects.all().order_by('-created_at')
    paginator = Paginator(topic_list, 30)  # Show 10 topics per page.

    page_number = request.GET.get('page')
    page_topics = paginator.get_page(page_number)

    return render(request, 'network/forum.html', {'page_topics': page_topics})

@login_required
def create_topic(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == 'POST':
        title = request.POST['title']
        forum_image = request.FILES.getlist("forum_image[]")
        post_content = request.POST['post_forum_content']
        topic = ForumTopic.objects.create(title=title, creator=request.user)
        ForumPost.objects.create(content=post_content, topic=topic, creator=request.user)
        for image in forum_image:
            ForumTopicImage.objects.create(content=topic, post_image=image)
        return redirect('forum')
    return render(request, 'network/create_topic.html')

@login_required
def view_topic(request, topic_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    topic = ForumTopic.objects.get(pk=topic_id)
    posts = topic.posts.all().order_by('created_at')
    return render(request, 'network/view_topic.html', {'topic': topic, 'posts': posts})

@login_required
def add_forum_post(request, topic_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == 'POST':
        post_content = request.POST['forum_post_content']
        topic = ForumTopic.objects.get(pk=topic_id)
        ForumPost.objects.create(content=post_content, topic=topic, creator=request.user)
        return redirect('view_topic', topic_id=topic_id)

def new_announcement(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == "POST":
        title = request.POST["announcement_title"]
        content = request.POST["announcement_content"]
        announcement_image = request.FILES.getlist("announcement_image[]")
        poster = request.user
        announcement = Announcement.objects.create(poster=poster, title=title, content=content)

        for image in announcement_image:
            AnnouncementPostImage.objects.create(content=announcement, post_image=image)  # Use objects.create
        return redirect("announcements")

    

    
def announcements(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    
    announcement_list = Announcement.objects.all().order_by('-created_at')
    paginator = Paginator(announcement_list, 30)  # Show 10 announcements per page.

    page_number = request.GET.get('page')
    page_announcements = paginator.get_page(page_number)

    return render(request, 'network/announcements.html', {'page_announcements': page_announcements})
    

@login_required
def like_count(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    post = Post.objects.all().order_by("id").reverse().select_related("user")
    return render(request, "network/likecount.html", {
        "posts": post
    })

from .custom_context_processors import user_connections


def profile(request, user_id):
    """Profile page; if not logged in, show share/deeplink page with OG (profile pic, name) for Facebook/WhatsApp."""
    user = get_object_or_404(User, pk=user_id)
    if not request.user.is_authenticated:
        base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com")
        canonical_url = f"{base_url}/profile/{user_id}/"
        app_url = f"1448://profile/{user_id}"
        display_name = user.get_full_name() or user.username
        og_image_url = _absolute_media_url(request, user.profile_pics) or _default_og_image_url(request)
        return render(
            request,
            "network/deeplink_redirect.html",
            _deeplink_context(
                canonical_url, app_url,
                title=f"{display_name} on 1448",
                description=f"View {display_name}'s profile on 1448.",
                og_title=display_name,
                og_description=f"View profile on 1448 — @{user.username}",
                og_image_url=og_image_url,
            ),
        )

    # Get the user's own posts (user already loaded above)


# Combine original post and shared post timestamps into a single queryset
    joined_posts = (
        Post.objects.filter(user=user)
        .annotate(combined_timestamp=Coalesce(F("sharepost__timestamp"), F("timestamp"), Value(datetime.min, output_field=DateTimeField())))
        | Post.objects.filter(sharepost__shared_to=user)
    )

# Order the queryset by the combined timestamp in descending order
    all_posts = joined_posts.distinct().order_by("-combined_timestamp")


    paginator = Paginator(all_posts, 30)  # Show 30 posts per page.
    page_number = request.GET.get('page')
    page_post = paginator.get_page(page_number)

    user_like = request.user

    following = Follow.objects.filter(following=user)
    follower = Follow.objects.filter(follower=user)
    # Assuming you have an instance of the User model (user_instance)
    


    try:
        checkFollowers = follower.filter(following=User.objects.get(pk=request.user.id))
        if len(checkFollowers) != 0:
            newFollowing = True
        else:
            newFollowing = False
    except:
        newFollowing = False

    return render(request, "network/user_profile.html", {
        
    "userProfile": user,
    "user_like": user_like,
    "page_post": page_post,
    "following": following,
    "follower": follower,
    "username": user.username,
    "isFollowing": newFollowing,
    "connections_data": user_connections(request, user_id=user_id),
})





@login_required
def edit_profile(request, user_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    
    user = User.objects.get(pk=user_id)
    
    if request.method == "POST":
        user.first_name = request.POST["1"]
        user.last_name = request.POST["2"]
        user.about = request.POST["3"]
        user.email = request.POST["4"]
        user.phone_number = request.POST["5"]
        user.save()

        # Redirect to the user profile page with updated context
        return HttpResponseRedirect(reverse("profile", args=[user_id]))

    # If the request method is not POST, handle GET request
    context = {
        "userProfile": user,
    }
    return render(request, "network/user_profile.html", context)



@login_required
def chat(request, user_id=None):
    """Messaging page - matches mobile app MessagesScreen.js"""
    if not request.user.is_authenticated:
        return HttpResponseRedirect(reverse('network_login'))
    
    user = request.user
    
    # Get friends list for sidebar
    following = Follow.objects.filter(follower=user).values_list('following', flat=True)
    followers = Follow.objects.filter(following=user).values_list('follower', flat=True)
    friends = set(following).intersection(followers)
    friends_list = User.objects.filter(id__in=friends)
    
    context = {
        'user': user,
        'friends_list': friends_list,
        'selected_user_id': user_id,
    }
    
    return render(request, "network/chat.html", context)

def _ensure_app_url_scheme(url):
    """Ensure app deep link URL always has full scheme 1448:// so clients never get protocol-relative //path."""
    if not url or not isinstance(url, str):
        return url
    url = url.strip()
    if url.startswith("1448://"):
        return url
    if url.startswith("//"):
        return "suqsphere:" + url
    return "1448://" + url.lstrip("/")


def _app_link_path(app_url):
    """Path after the custom scheme, including an optional query string."""
    url = _ensure_app_url_scheme(app_url) or ""
    for prefix in ("1448://", "app1448://", "suqsphere://"):
        if url.startswith(prefix):
            return url[len(prefix):]
    return url.lstrip("/")


def _open_url_fields(app_url):
    """
    Schemes the installed apps actually register.
    iOS cannot use a scheme that starts with a digit, so it is app1448://.
    Android builds register 1448://; an intent URL opens that app, or the Play Store if it is missing.
    """
    from urllib.parse import quote

    path = _app_link_path(app_url)
    play = "https://play.google.com/store/apps/details?id=com.app.suqsphere"
    return {
        "ios_open_url": f"app1448://{path}",
        "android_open_url": (
            f"intent://{path}#Intent;scheme=1448;package=com.app.suqsphere;"
            f"S.browser_fallback_url={quote(play, safe='')};end"
        ),
    }


def _deeplink_context(canonical_url, app_url, title, description, og_title=None, og_description=None, og_image_url=None):
    app_url = _ensure_app_url_scheme(app_url)
    base = {
        "canonical_url": canonical_url,
        "app_url": app_url,
        "title": title,
        "description": description,
        "android_store_url": "https://play.google.com/store/apps/details?id=com.app.suqsphere",
        "ios_store_url": "https://apps.apple.com/us/app/suqsphere/id6759906810",
        **_open_url_fields(app_url),
    }
    if og_title is not None:
        base["og_title"] = og_title
    if og_description is not None:
        base["og_description"] = og_description
    if og_image_url:
        base["og_image_url"] = og_image_url
    return base


def post_link(request, post_id):
    """Public share/deep-link for post (path: /post/<id>). Rich OG: post image + content snippet."""
    post = get_object_or_404(Post, pk=post_id)
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com")
    canonical_url = f"{base_url}/post/{post_id}"
    app_url = f"1448://post_content/{post_id}"
    content = (post.postContent[:160] + "…") if post.postContent and len(post.postContent) > 160 else (post.postContent or "Post on 1448")
    first_img = post.post_images.first()
    og_image_url = _absolute_media_url(request, first_img.post_image if first_img else None) or _default_og_image_url(request)
    return render(
        request,
        "network/deeplink_redirect.html",
        _deeplink_context(
            canonical_url, app_url,
            title="Post on 1448",
            description=content,
            og_title="Post on 1448",
            og_description=content,
            og_image_url=og_image_url,
        ),
    )


def post_content(request, post_id):
    """
    Public share/deep-link entry for a post (path: /post_content/<id>).

    - If the web session is authenticated, render the legacy web post page.
    - Otherwise, render a lightweight "Open in app" page with rich OG for sharing.
    """
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com")
    comment_id = request.GET.get("comment", "").strip()
    canonical_url = f"{base_url}/post_content/{post_id}" + (f"?comment={comment_id}" if comment_id else "")
    app_url = f"1448://post_content/{post_id}" + (f"?comment={comment_id}" if comment_id else "")

    if not request.user.is_authenticated:
        try:
            post = Post.objects.get(pk=post_id)
            content = (post.postContent[:160] + "…") if post.postContent and len(post.postContent) > 160 else (post.postContent or "Post on 1448")
            first_img = post.post_images.first()
            og_image_url = _absolute_media_url(request, first_img.post_image if first_img else None) or _default_og_image_url(request)
        except Post.DoesNotExist:
            content = "This post opens in the 1448 app."
            og_image_url = _default_og_image_url(request)
        return render(
            request,
            "network/deeplink_redirect.html",
            _deeplink_context(
                canonical_url, app_url,
                title="Open Post in 1448",
                description=content,
                og_title="Post on 1448",
                og_description=content,
                og_image_url=og_image_url,
            ),
        )

    post = Post.objects.get(pk=post_id)
    allComments = Comment.objects.filter(post=post)
    return render(
        request,
        "network/post_content.html",
        {
            "posts": post,
            "allComments": allComments,
        },
    )


def _absolute_media_url(request, file_field):
    """Build absolute URL for a FileField/ImageField for OG tags. Uses fixed FRONTEND_URL so Facebook's crawler always gets a canonical, fetchable URL."""
    if not file_field:
        return None
    url = file_field.url
    if url.startswith("http"):
        return url
    base = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    return base + (url if url.startswith("/") else "/" + url)


def _default_og_image_url(request):
    """Fallback OG image (e.g. for reels/gigs or when content has no image). Uses fixed domain so crawlers can fetch it."""
    base = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    return base + "/static/landing/og-image.png"


def group_join_link(request, group_id):
    """Public share link for groups (Facebook/WhatsApp). Opens app + join flow; rich OG.

    Always render the open-in-app page. A missing group used to 404 ("page not found"),
    which is what people saw after the shared link failed to open the app.
    """
    group = Group.objects.filter(pk=group_id).first()
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    canonical_url = f"{base_url}/join-group/{group_id}/"
    app_url = f"1448://join-group/{group_id}"
    if group:
        title = group.name[:70] + "…" if len(group.name) > 70 else group.name
        desc = (
            (group.description[:160] + "…")
            if group.description and len(group.description) > 160
            else (group.description or f"Join {group.name} on 1448.")
        )
        og_image_url = _absolute_media_url(request, group.image if group.image else None) or _default_og_image_url(request)
    else:
        title = "Group"
        desc = "Open this group in the 1448 app."
        og_image_url = _default_og_image_url(request)
    return render(
        request,
        "network/deeplink_redirect.html",
        _deeplink_context(
            canonical_url,
            app_url,
            title=f"Join group on 1448 — {title}",
            description=desc,
            og_title=title,
            og_description=desc,
            og_image_url=og_image_url,
        ),
    )


def product_link(request, product_id):
    """Public share/deep-link entry for a marketplace product. Rich OG: image, title, description."""
    product = get_object_or_404(Product, pk=product_id)
    canonical_url = f"{getattr(settings, 'FRONTEND_URL', 'https://fourteenfortyeight.com')}/product/{product_id}"
    app_url = _ensure_app_url_scheme(f"1448://product/{product_id}")
    first_img = product.images.first()
    og_image_url = _absolute_media_url(request, first_img.image if first_img else None) or _default_og_image_url(request)
    title = product.title[:70] + "…" if len(product.title) > 70 else product.title
    desc = (product.description[:160] + "…") if product.description and len(product.description) > 160 else (product.description or "View on 1448")
    return render(
        request,
        "network/deeplink_redirect.html",
        _deeplink_context(
            canonical_url,
            app_url,
            title=f"Open in 1448 — {title}",
            description=desc,
            og_title=title,
            og_description=desc,
            og_image_url=og_image_url,
        ),
    )


def reel_link(request, reel_id):
    """Public share/deep-link entry for a reel. Rich OG: caption; image from reel thumbnail when available."""
    reel = get_object_or_404(Reel, pk=reel_id)
    comment_id = request.GET.get("comment", "").strip()
    canonical_url = f"{getattr(settings, 'FRONTEND_URL', 'https://fourteenfortyeight.com')}/reels/{reel_id}/" + (f"?comment={comment_id}" if comment_id else "")
    app_url = _ensure_app_url_scheme(f"1448://reel/{reel_id}" + (f"?comment={comment_id}" if comment_id else ""))
    caption = (reel.caption[:160] + "…") if reel.caption and len(reel.caption) > 160 else (reel.caption or "Watch on 1448")
    og_image_url = _absolute_media_url(request, reel.thumbnail) or _default_og_image_url(request)
    return render(
        request,
        "network/deeplink_redirect.html",
        _deeplink_context(
            canonical_url,
            app_url,
            title="Reel on 1448",
            description=caption,
            og_title="Reel on 1448",
            og_description=caption,
            og_image_url=og_image_url,
        ),
    )


def gig_link(request, gig_id):
    """Public share/deep-link entry for a gig. Rich OG: title, description, budget."""
    gig = get_object_or_404(Gig, pk=gig_id)
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com")
    canonical_url = f"{base_url}/gig/{gig_id}"
    app_url = f"1448://gig/{gig_id}"
    title = gig.title[:70] + "…" if len(gig.title) > 70 else gig.title
    desc = (gig.description[:160] + "…") if gig.description and len(gig.description) > 160 else (gig.description or "Gig on 1448")
    price_str = ""
    if gig.currency:
        price_str = f" — {gig.currency.currencyName} {gig.budget:,.0f}"
    og_description = desc + price_str
    og_image_url = _default_og_image_url(request)
    return render(
        request,
        "network/deeplink_redirect.html",
        _deeplink_context(
            canonical_url, app_url,
            title=f"Gig on 1448 — {title}",
            description=og_description,
            og_title=title,
            og_description=og_description,
            og_image_url=og_image_url,
        ),
    )


def open_app_section(request, section):
    """Email entry for a specific app screen. Path stays under /open/ so app links match."""
    sections = {
        "post": (
            "open/post",
            "1448 — Write a post",
            "Write a post in the 1448 app.",
            "Write a post",
            "Share an update on 1448.",
            "/app/",
        ),
        "reels": (
            "open/reels",
            "1448 — Reels",
            "Watch and share reels in the 1448 app.",
            "Reels",
            "Watch and share reels on 1448.",
            "/app/",
        ),
        "story": (
            "open/story",
            "1448 — Add a story",
            "Add a story in the 1448 app.",
            "Add a story",
            "Add a story on 1448.",
            "/app/",
        ),
        "people": (
            "open/people",
            "1448 — Find people",
            "Find people to follow in the 1448 app.",
            "Find people",
            "Find people to follow on 1448.",
            "/app/search",
        ),
        "groups": (
            "open/groups",
            "1448 — Groups",
            "Join groups in the 1448 app.",
            "Groups",
            "Join groups on 1448.",
            "/app/",
        ),
        "wallet": (
            "open/wallet",
            "1448 — Wallet",
            "Open your wallet in the 1448 app.",
            "Wallet",
            "Pay and get paid in the 1448 app.",
            "/app/",
        ),
        "profile": (
            "open/profile",
            "1448 — Your profile",
            "Edit your profile in the 1448 app.",
            "Your profile",
            "Add your name and photo on 1448.",
            "/app/settings",
        ),
        "artisan-profile": (
            "open/artisan-profile",
            "1448 — Artisan profile",
            "Set up your artisan profile in the 1448 app.",
            "Artisan profile",
            "Set up your artisan profile so people can hire you.",
            "/app/",
        ),
    }
    path, title, description, og_title, og_description, web_path = sections[section]
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    canonical_url = f"{base_url}/{path}/"
    ctx = _deeplink_context(
        canonical_url,
        f"1448://{path}",
        title=title,
        description=description,
        og_title=og_title,
        og_description=og_description,
        og_image_url=_default_og_image_url(request),
    )
    ctx["web_url"] = f"{base_url}{web_path}"
    return render(request, "network/deeplink_redirect.html", ctx)


def open_app_feed(request):
    """Email / share entry: open mobile app home feed (matches Android pathPrefix /open/)."""
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    canonical_url = f"{base_url}/open/feed/"
    app_url = "1448://open/feed"
    ctx = _deeplink_context(
        canonical_url,
        app_url,
        title="1448 — Home & feed",
        description="Open the 1448 app to post, comment, and browse your feed.",
        og_title="1448 — Feed",
        og_description="Post, comment, and connect on 1448.",
        og_image_url=_default_og_image_url(request),
    )
    ctx["ios_store_url"] = "https://apps.apple.com/us/app/suqsphere/id6759906810"
    ctx["web_url"] = f"{base_url}/app/"
    return render(request, "network/deeplink_redirect.html", ctx)


def open_app_marketplace(request):
    """Email / share entry: open mobile app marketplace hub."""
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    canonical_url = f"{base_url}/open/marketplace/"
    app_url = "1448://open/marketplace"
    ctx = _deeplink_context(
        canonical_url,
        app_url,
        title="1448 — Marketplace",
        description="Browse and shop on 1448 with escrow protection — in the app.",
        og_title="1448 — Marketplace",
        og_description="Browse products and shop securely on 1448.",
        og_image_url=_default_og_image_url(request),
    )
    ctx["ios_store_url"] = "https://apps.apple.com/us/app/suqsphere/id6759906810"
    ctx["web_url"] = f"{base_url}/app/market"
    return render(request, "network/deeplink_redirect.html", ctx)


def open_app_gigs(request):
    """Email / share entry: open mobile app gigs & jobs hub."""
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    canonical_url = f"{base_url}/open/gigs/"
    app_url = "1448://open/gigs"
    ctx = _deeplink_context(
        canonical_url,
        app_url,
        title="1448 — Gigs & jobs",
        description="Post jobs, apply to gigs, and manage work — in the 1448 app.",
        og_title="1448 — Gigs & jobs",
        og_description="Find gigs and hire on 1448.",
        og_image_url=_default_og_image_url(request),
    )
    ctx["ios_store_url"] = "https://apps.apple.com/us/app/suqsphere/id6759906810"
    ctx["web_url"] = f"{base_url}/app/gigs"
    return render(request, "network/deeplink_redirect.html", ctx)


def open_app_artisans(request):
    """Email / share entry: open mobile app artisans hub."""
    base_url = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    canonical_url = f"{base_url}/open/artisans/"
    app_url = "1448://open/artisans"
    ctx = _deeplink_context(
        canonical_url,
        app_url,
        title="1448 — Artisans",
        description="Find local trades, book experts, and post job requests — in the 1448 app.",
        og_title="1448 — Artisans",
        og_description="Hire plumbers, electricians, mechanics and more on 1448.",
        og_image_url=_default_og_image_url(request),
    )
    ctx["ios_store_url"] = "https://apps.apple.com/us/app/suqsphere/id6759906810"
    return render(request, "network/deeplink_redirect.html", ctx)


def _serve_spa_frontend(request, path, dist_setting_key, build_hint):
    """Serve a Vite/React SPA build with client-side routing fallback."""
    dist = getattr(settings, dist_setting_key, "")
    if not dist or not os.path.isdir(dist):
        return HttpResponse(
            f"<h1>Web app not built</h1><p>Run: {build_hint}</p>",
            status=503,
            content_type="text/html",
        )
    safe_path = (path or "").strip("/")
    if not safe_path:
        safe_path = "index.html"
    file_path = os.path.join(dist, safe_path)
    if os.path.isdir(file_path):
        file_path = os.path.join(file_path, "index.html")
    if not os.path.isfile(file_path):
        file_path = os.path.join(dist, "index.html")
        if not os.path.isfile(file_path):
            raise Http404("SPA index.html not found")
    content_type = "text/html"
    if file_path.endswith(".js"):
        content_type = "application/javascript"
    elif file_path.endswith(".css"):
        content_type = "text/css"
    elif file_path.endswith(".json"):
        content_type = "application/json"
    elif file_path.endswith(".svg"):
        content_type = "image/svg+xml"
    elif file_path.endswith(".png"):
        content_type = "image/png"
    elif file_path.endswith(".webp"):
        content_type = "image/webp"
    elif file_path.endswith(".woff2"):
        content_type = "font/woff2"
    return FileResponse(open(file_path, "rb"), content_type=content_type)


def serve_artisan_web(request, path=""):
    """Serve Artisan SPA static assets from handy-pros-africa/dist at /artisan/."""
    return _serve_spa_frontend(
        request,
        path,
        "ARTISAN_FRONTEND_DIST",
        "cd handy-pros-africa && npm install && npm run build",
    )


def serve_platform_web(request, path=""):
    """Serve platform web SPA (social, market, gigs) at /app/."""
    return _serve_spa_frontend(
        request,
        path,
        "PLATFORM_WEB_FRONTEND_DIST",
        "cd platform-web && npm install && npm run build",
    )


def page_not_found(request, exception):
    """Branded 404 — referenced by handler404 in project4.urls."""
    home = getattr(settings, "FRONTEND_URL", "https://fourteenfortyeight.com").rstrip("/")
    return render(
        request,
        "404.html",
        {
            "home_url": home,
            "android_store_url": "https://play.google.com/store/apps/details?id=com.app.suqsphere",
            "ios_store_url": "https://apps.apple.com/us/app/suqsphere/id6759906810",
        },
        status=404,
    )


def not_found_page(request):
    """Same page at /404/ (e.g. preview); unknown URLs use handler404 when DEBUG is False."""
    return page_not_found(request, None)


class CustomPasswordResetView(PasswordResetView):
    email_template_name = 'network/reset_password_email.html'
    success_url = reverse_lazy('password_reset_done')
    template_name = 'network/reset_password.html'



@login_required
def addComment(request, post_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == 'POST':
        # Retrieve the JSON data from the request body
        data = json.loads(request.body.decode('utf-8'))
        message = data.get('newComment')
        print(message)
        
        post = Post.objects.get(id=post_id)
        author = request.user
        comment = Comment.objects.create(author=author, post=post, message=message)
        
        # Create a dictionary with comment data to return as JSON
        comment_data = {
            'id': comment.id,
            'author_username': comment.author.username,
            'message': comment.message,
            # Add other comment properties here as needed.
        }

        return JsonResponse({'success': True, 'data': comment_data})
    else:
        return JsonResponse({'success': False, 'error': 'Invalid request method'})







@login_required
def profile_pic(request, user_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if not request.user.is_authenticated:
        error_message = "You need to log in to access this page"
        return render(request, "network/register.html")


@login_required
def post_image(request, post_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")


@login_required
def newPost(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    
    if request.method == "POST":
        post_content = request.POST["post_content"]
        post_images = request.FILES.getlist("post_image[]")
        user = User.objects.get(pk=request.user.id)
        
        # Create the Post instance with content and user
        post = Post.objects.create(postContent=post_content, user=user)
        
        from network.utils.upload_validation import validate_uploaded_image

        for image in post_images:
            img_err = validate_uploaded_image(image)
            if img_err:
                messages.error(request, img_err)
                return HttpResponseRedirect(reverse("newPost"))
            PostImage.objects.create(postContent=post, post_image=image)

        if user.is_staff or user.is_superuser:
            from network.notifications.tasks import broadcast_admin_post_task

            broadcast_admin_post_task.delay(post.id, user.id)

        return HttpResponseRedirect(reverse("profile", args=[user.id]))




@login_required
def follow(request):
   if not request.user.is_authenticated:
        return render(request, "network/error.html")
   user_follow = request.POST["followUser"]
   current_user = User.objects.get(pk=request.user.id)
   userFollowData =User.objects.get(username=user_follow)
   saveFollowers = Follow(following=current_user, follower=userFollowData)
   saveFollowers.save()
   user_id = userFollowData.id
   return HttpResponseRedirect(reverse(profile, kwargs={'user_id': user_id}))




@login_required
def unfollow(request):
   if not request.user.is_authenticated:
        return render(request, "network/error.html")
   user_follow = request.POST["followUser"]
   current_user = User.objects.get(pk=request.user.id)
   userFollowData =User.objects.get(username=user_follow)
   saveFollowers = Follow.objects.get(following=current_user, follower=userFollowData)
   saveFollowers.delete()
   user_id = userFollowData.id
   return HttpResponseRedirect(reverse("index"))


@login_required
def following(request):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")

    current_user = User.objects.get(pk=request.user.id)
    following = Follow.objects.filter(following=current_user)

    # Get the posts by the users the current user is following
    followingPosts = Post.objects.filter(user__in=[f.follower for f in following]).order_by('-timestamp')

    paginator = Paginator(followingPosts, 30)  # Show 20 contacts per page.
    page_number = request.GET.get('page')
    page_post = paginator.get_page(page_number)

    return render(request, "network/following.html", {
        "page_post": page_post
    })

@login_required
def friends_list(request):
    friends = user_connections(request).get('friends', [])  # Use the custom context processor to get friends
    friends_per_page = 81  # Set the number of friends per page

    paginator = Paginator(friends, friends_per_page)
    page = request.GET.get('page', 1)

    try:
        friends = paginator.page(page)
    except PageNotAnInteger:
        friends = paginator.page(1)
    except EmptyPage:
        friends = paginator.page(paginator.num_pages)

    return render(request, 'network/friends_list.html', {'friends': friends})


@login_required
def edit(request, post_id):
    if not request.user.is_authenticated:
        return render(request, "network/error.html")
    if request.method == "POST":
        data = json.loads(request.body)
        edit_post = Post.objects.get(pk=post_id)
        edit_post.postContent = data["content"]
        edit_post.save()
        return JsonResponse({"message": "Change successful", "data": data["content"]})


@csrf_exempt
@ensure_csrf_cookie
@never_cache
def login_view(request):
    if request.method == "POST":
        if not origin_ok(request):
            return render(request, "network/login.html", {
                "message": "Invalid username and/or password."
            })

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "network/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "network/login.html")


def logout_view(request):
    logout(request)
    return render(request, "network/login.html")

def terms(request):
    return render(request, "network/terms.html")

def privacy_policy(request):
    return render(request, "network/privacy-policy.html")

def delete_account(request):
    return render(request, "network/delete-account.html")

def csae(request):
    return render(request, "network/csae.html")

def register(request):
    if request.method == "POST":
        from network.captcha import turnstile_required, verify_turnstile_token

        if turnstile_required():
            token = (request.POST.get("captcha_token") or request.POST.get("cf-turnstile-response") or "").strip()
            ok, err = verify_turnstile_token(token, remote_ip=request.META.get("REMOTE_ADDR"))
            if not ok:
                form = RegistrationForm(request.POST, request.FILES)
                form.add_error(None, err)
                return render(request, "network/register.html", {
                    'form': form,
                    'turnstile_site_key': (getattr(settings, 'TURNSTILE_SITE_KEY', '') or ''),
                })

        form = RegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            password = form.cleaned_data['password']
            user.set_password(password)

            # Save the profile picture if provided
            profile_pic = form.cleaned_data.get('profile_pic')
            if profile_pic:
                user.profile_pic = profile_pic

            user.save()
            login(request, user)
            return redirect('index')
    else:
        form = RegistrationForm()
    return render(request, "network/register.html", {
        'form': form,
        'turnstile_site_key': (getattr(settings, 'TURNSTILE_SITE_KEY', '') or ''),
    })



# Store listings (used by get-app smart link / QR)
APP_STORE_URL = "https://apps.apple.com/us/app/suqsphere/id6759906810"
PLAY_STORE_URL = "https://play.google.com/store/apps/details?id=com.app.suqsphere"

# Ask Chrome to send high-entropy Client Hints (Sec-CH-UA-Model, etc.). Without these
# headers, Pixel / Android often omit "android" from UA *and* JS getHighEntropyValues
# stays empty until the document opts in — Critical-CH triggers one automatic retry.
_ACCEPT_CH = (
    "Sec-CH-UA-Model, Sec-CH-UA-Platform, Sec-CH-UA-Platform-Version, "
    "Sec-CH-UA-Mobile, Sec-CH-UA, Sec-CH-UA-Full-Version-List"
)
_PERMISSIONS_POLICY_CH = (
    "ch-ua-model=(self), ch-ua-platform=(self), ch-ua-platform-version=(self), "
    "ch-ua-arch=(self), ch-ua-mobile=(self), ch-ua-full-version-list=(self)"
)


def _ch_val(meta, header_key):
    """Normalize a Client Hint request header (strip wrapping quotes)."""
    return (meta.get(header_key) or "").strip().strip('"').strip("'")


def detect_get_app_store_from_headers(request):
    """
    Best-effort store from Sec-CH-UA-* and User-Agent (after Critical-CH retry, Model
    is usually present on Pixel / Chrome).
    Returns 'ios', 'android', or None.
    """
    meta = request.META
    ua = (meta.get("HTTP_USER_AGENT") or "").lower()
    platform = _ch_val(meta, "HTTP_SEC_CH_UA_PLATFORM").lower()
    model = _ch_val(meta, "HTTP_SEC_CH_UA_MODEL").lower()
    sec_ua = (meta.get("HTTP_SEC_CH_UA") or "").lower()

    if platform == "ios":
        return "ios"
    if platform == "android":
        return "android"

    if "iphone" in ua or "ipad" in ua or "ipod" in ua:
        return "ios"
    if "macintosh" in ua and "mobile/" in ua:
        return "ios"

    if "android" in ua or "android" in sec_ua:
        return "android"

    if model:
        if any(x in model for x in ("iphone", "ipad", "ipod")):
            return "ios"
        if any(
            x in model
            for x in (
                "pixel",
                "nexus",
                "galaxy",
                "sm-",
                "motorola",
                "moto",
                "xiaomi",
                "redmi",
                "poco",
                "oneplus",
                "oppo",
                "vivo",
                "nokia",
                "huawei",
                "honor",
                "nothing",
                "realme",
                "sony",
                "fairphone",
                "black shark",
                "iqoo",
            )
        ):
            return "android"

    if "; wv)" in ua or "okhttp" in ua or "dalvik" in ua or "edga" in ua:
        return "android"

    xrw = (meta.get("HTTP_X_REQUESTED_WITH") or "").lower()
    if xrw.startswith("com.android.") or ".android." in xrw:
        return "android"

    return None


def smart_app_download(request):
    """
    QR / universal get-app: interstitial + JS, with server hints from Client Hints
    after Chrome's Critical-CH retry (fixes Pixel / reduced UA without "android").
    """
    initial = detect_get_app_store_from_headers(request)
    resp = render(
        request,
        "network/get_app_redirect.html",
        {
            "app_store_url": APP_STORE_URL,
            "play_store_url": PLAY_STORE_URL,
            "initial_store": initial,
        },
    )
    resp["Cache-Control"] = "no-store, max-age=0, must-revalidate"
    resp["Pragma"] = "no-cache"
    resp["Accept-CH"] = _ACCEPT_CH
    resp["Permissions-Policy"] = _PERMISSIONS_POLICY_CH
    resp["Vary"] = "Sec-CH-UA-Model, Sec-CH-UA-Platform, Sec-CH-UA-Mobile, User-Agent"
    if initial is None:
        resp["Critical-CH"] = "Sec-CH-UA-Model, Sec-CH-UA-Platform"
    return resp


def assetlinks(request):
    file_path = os.path.join(settings.BASE_DIR, 'network', 'static', '.well-known', 'assetlinks.json')
    if os.path.exists(file_path):
        return FileResponse(open(file_path, 'rb'), content_type='application/json')
    else:
        raise Http404("assetlinks.json not found")
    
class CustomPasswordResetView(PasswordResetView):
    template_name = 'registration/password_reset_form.html'
    success_url = reverse_lazy('registration/password_reset_done')
    email_template_name = 'registration/password_reset_email.html'

    def form_valid(self, form):
        context = {'email': form.cleaned_data['email']}
        return render(self.request, self.template_name, context)

class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'registration/password_reset_done'


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'registration/password_reset_confirm.html'
    success_url = reverse_lazy('registration/password_reset_complete')


class CustomPasswordResetCompleteView(TemplateView):
    template_name = 'registration/password_reset_complete.html'