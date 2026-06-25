"""Dedicated gig-scoped chat helpers (marketplace gigs + artisan direct bookings)."""
from django.db.models import Q
from rest_framework import status
from rest_framework.response import Response

from network.models import Gig, GigApplication, GigChatMessage, User


def _serialize_message(msg, gig, viewer):
    other_id = msg.recipient_id if msg.sender_id == viewer.id else msg.sender_id
    return {
        'id': str(msg.id),
        'gig_id': str(gig.id),
        'job_id': str(gig.id),
        'sender_id': str(msg.sender_id),
        'receiver_id': str(other_id),
        'content': msg.content,
        'is_read': msg.is_read or msg.sender_id == viewer.id,
        'created_at': msg.created_at.isoformat(),
    }


def assert_gig_chat_allowed(gig, user, other_user):
    """Return None if allowed, else an error string."""
    if user.id == other_user.id:
        return 'Cannot chat with yourself.'

    user_is_client = user.id == gig.client_id
    other_is_client = other_user.id == gig.client_id
    if not user_is_client and not other_is_client:
        return 'You are not a participant in this gig chat.'

    non_client = other_user if user_is_client else user

    if gig.is_direct_booking:
        if gig.is_open_job:
            from network.api.hire_shared import _expert_has_skill_for_gig
            from network.models import ArtisanProfile

            if user_is_client:
                if gig.artisan_quotes.filter(expert_id=non_client.id).exists():
                    return None
                if _expert_has_skill_for_gig(non_client, gig):
                    return None
                return 'You can only chat with experts who have proposed on this job.'
            if ArtisanProfile.objects.filter(user=user, is_active=True).exists():
                return None
            return 'Only registered artisans can chat on open jobs.'
        if gig.selected_freelancer_id != non_client.id:
            return 'This artisan booking does not include that user.'
        return None

    if gig.listing_type == 'offer':
        return None

    if non_client.id == gig.selected_freelancer_id:
        return None
    if GigApplication.objects.filter(gig=gig, freelancer=non_client).exists():
        return None
    return 'User must have applied to this gig before chatting.'


def get_gig_chat_thread(gig, user, other_user):
    return GigChatMessage.objects.filter(
        gig=gig,
    ).filter(
        Q(sender=user, recipient=other_user) | Q(sender=other_user, recipient=user)
    ).select_related('sender', 'recipient').order_by('created_at')


def list_gig_chat_messages(gig, user, other_user):
    messages = list(get_gig_chat_thread(gig, user, other_user))
    GigChatMessage.objects.filter(
        gig=gig, recipient=user, sender=other_user, is_read=False,
    ).update(is_read=True)
    return [_serialize_message(m, gig, user) for m in messages]


def create_gig_chat_message(gig, sender, recipient, content):
    return GigChatMessage.objects.create(
        gig=gig,
        sender=sender,
        recipient=recipient,
        content=content,
    )


def resolve_gig_chat_users(gig, user, other_user_id):
    try:
        gig = Gig.objects.select_related('client', 'selected_freelancer').get(pk=gig.pk)
        other_user = User.objects.get(pk=other_user_id)
    except User.DoesNotExist:
        return None, None, Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

    err = assert_gig_chat_allowed(gig, user, other_user)
    if err:
        return None, None, Response({'error': err}, status=status.HTTP_403_FORBIDDEN)
    return gig, other_user, None
