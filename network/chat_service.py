"""Shared direct-message helpers for HTTP API and WebSocket consumer."""

from datetime import timedelta

from django.utils import timezone

from network.models import (
    MESSAGE_REACTION_TYPES,
    Conversation,
    Follow,
    Message,
    MessageReaction,
)
from network.notifications.service import NotificationService

MESSAGE_MAX_LENGTH = 500
MESSAGE_EDIT_WINDOW = timedelta(hours=24)
MESSAGE_REACTION_KEYS = {key for key, _ in MESSAGE_REACTION_TYPES}


def users_are_friends(user_a, user_b):
    return (
        Follow.objects.filter(follower=user_a, following=user_b).exists()
        and Follow.objects.filter(follower=user_b, following=user_a).exists()
    )


def get_or_create_dm_conversation(user, other_user):
    """Return (conversation, is_friend) for a 1:1 chat."""
    is_friend = users_are_friends(user, other_user)
    conversation = (
        Conversation.objects.filter(participants=user)
        .filter(participants=other_user)
        .first()
    )
    if not conversation:
        conversation = Conversation.objects.create(
            status='accepted' if is_friend else 'pending',
            requested_by=user,
        )
        conversation.participants.add(user, other_user)
    return conversation, is_friend


def assert_participant(conversation, user):
    if not conversation.participants.filter(pk=user.pk).exists():
        raise PermissionError('Not a participant in this conversation')


def reload_message(message_id):
    return (
        Message.objects.select_related('sender', 'reply_to', 'reply_to__sender', 'story')
        .prefetch_related('reactions')
        .get(pk=message_id)
    )


def broadcast_conversation(conversation_id, payload):
    """Push a chat event to anyone listening on the conversation socket."""
    try:
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer

        layer = get_channel_layer()
        if not layer or not conversation_id:
            return
        kind = payload.get('type') or 'chat_message'
        if kind == 'chat_message':
            body = {k: v for k, v in payload.items() if k != 'type'}
            body['event'] = 'chat_message'
            async_to_sync(layer.group_send)(
                f'chat_{conversation_id}',
                {'type': 'chat_message', **body},
            )
        else:
            async_to_sync(layer.group_send)(
                f'chat_{conversation_id}',
                {'type': 'chat_event', 'payload': payload},
            )
    except Exception:
        pass


def message_for_participant(message_id, user):
    message = (
        Message.objects.select_related('conversation', 'sender', 'reply_to', 'reply_to__sender', 'story')
        .prefetch_related('reactions')
        .filter(pk=message_id)
        .first()
    )
    if not message:
        return None
    if not message.conversation.participants.filter(pk=user.pk).exists():
        return None
    return message


def _clean_content(content, required=True):
    text = (content or '').strip()
    if required and not text:
        raise ValueError('Message content is required')
    if len(text) > MESSAGE_MAX_LENGTH:
        raise ValueError(f'Message must be {MESSAGE_MAX_LENGTH} characters or fewer')
    return text


def _assert_can_send(conversation, sender, *, story=None):
    assert_participant(conversation, sender)
    if conversation.status == 'accepted' or conversation.requested_by == sender:
        return
    if story is not None:
        conversation.status = 'accepted'
        conversation.save(update_fields=['status'])
        return
    raise ValueError(
        'Cannot send messages to a pending conversation. Please wait for approval.'
    )


def _resolve_reply_to(conversation, reply_to_id):
    if not reply_to_id:
        return None
    try:
        reply_to_id = int(reply_to_id)
    except (TypeError, ValueError):
        raise ValueError('Invalid reply target')
    parent = Message.objects.filter(pk=reply_to_id, conversation=conversation).first()
    if not parent:
        raise ValueError('You can only reply to a message in this conversation')
    if parent.deleted_at:
        raise ValueError('That message was deleted')
    return parent


def reaction_counts(message, viewer=None):
    counts = {key: 0 for key in MESSAGE_REACTION_KEYS}
    my_reaction = None
    reactions = list(message.reactions.all())
    for row in reactions:
        if row.reaction_type in counts:
            counts[row.reaction_type] += 1
        if viewer is not None and row.user_id == getattr(viewer, 'id', None):
            my_reaction = row.reaction_type
    return counts, my_reaction


def reply_preview(message):
    parent = message.reply_to
    if not parent:
        return None
    username = getattr(parent.sender, 'username', '') or ''
    if parent.deleted_at:
        return {
            'id': parent.id,
            'sender_id': parent.sender_id,
            'sender_username': username,
            'content': '',
            'is_deleted': True,
            'is_e2ee': False,
        }
    preview = {
        'id': parent.id,
        'sender_id': parent.sender_id,
        'sender_username': username,
        'content': '' if parent.is_e2ee else (parent.content or '')[:80],
        'is_deleted': False,
        'is_e2ee': bool(parent.is_e2ee),
    }
    if parent.is_e2ee:
        preview['ciphertext'] = parent.ciphertext or ''
        preview['e2ee_nonce'] = parent.e2ee_nonce or ''
    return preview


def story_reply_payload(message, request=None):
    if not message.story_id and not message.story_caption and not message.story_preview:
        return None
    from network.chat_media import absolute_file_url
    story = getattr(message, 'story', None)
    return {
        'story_id': message.story_id,
        'preview_url': absolute_file_url(message.story_preview, request),
        'caption': message.story_caption or '',
        'media_type': message.story_media_type or '',
        'is_active': bool(story and story.is_active()) if story else False,
    }


def attachment_payload(message, request=None):
    if message.deleted_at or not message.attachment:
        return None
    from network.chat_media import absolute_file_url
    payload = {
        'kind': message.attachment_kind,
        'url': absolute_file_url(message.attachment, request),
        'name': '' if message.is_e2ee else (message.attachment_name or os_basename(message.attachment.name)),
        'mime': '' if message.is_e2ee else (message.attachment_mime or ''),
        'encrypted': bool(message.is_e2ee),
    }
    if message.is_e2ee:
        payload['nonce'] = message.attachment_nonce or ''
        payload['meta_cipher'] = message.attachment_meta_cipher or ''
    return payload


def os_basename(name):
    import os
    return os.path.basename(name or '')


def serialize_message(message, viewer=None, request=None):
    counts, my_reaction = reaction_counts(message, viewer)
    sender = message.sender
    profile = None
    if getattr(sender, 'profile_pics', None):
        try:
            profile = str(sender.profile_pics)
        except Exception:
            profile = None
    return {
        'id': message.id,
        'sender': {
            'id': sender.id,
            'username': sender.username,
            'profile_pics': profile,
        },
        'content': '' if message.deleted_at or message.is_e2ee else message.content,
        'timestamp': message.timestamp.isoformat() if message.timestamp else None,
        'edited_at': message.edited_at.isoformat() if message.edited_at else None,
        'is_deleted': bool(message.deleted_at),
        'is_e2ee': bool(message.is_e2ee),
        'ciphertext': '' if message.deleted_at else (message.ciphertext or ''),
        'e2ee_nonce': '' if message.deleted_at else (message.e2ee_nonce or ''),
        'reply_to': reply_preview(message),
        'reactions': counts,
        'my_reaction': my_reaction,
        'story_reply': None if message.deleted_at else story_reply_payload(message, request),
        'attachment': None if message.deleted_at else attachment_payload(message, request),
    }


def _parse_e2ee(e2ee):
    if not e2ee:
        return None
    ciphertext = (e2ee.get('ciphertext') or '').strip()
    nonce = (e2ee.get('e2ee_nonce') or e2ee.get('nonce') or '').strip()
    if not ciphertext or not nonce:
        raise ValueError('Encrypted message is incomplete')
    if len(ciphertext) > 12000 or len(nonce) > 64:
        raise ValueError('Encrypted message is too large')
    return {
        'ciphertext': ciphertext,
        'e2ee_nonce': nonce,
        'attachment_nonce': (e2ee.get('attachment_nonce') or '').strip()[:64],
        'attachment_meta_cipher': (e2ee.get('attachment_meta_cipher') or '').strip()[:4000],
        'attachment_kind': (e2ee.get('attachment_kind') or '').strip()[:10],
    }


def send_conversation_message(
    conversation,
    sender,
    content,
    reply_to_id=None,
    story=None,
    uploaded=None,
    e2ee=None,
):
    """
    Persist a DM and notify recipients. Raises ValueError / PermissionError on policy blocks.
    """
    e2ee_fields = _parse_e2ee(e2ee) if e2ee else None
    if e2ee_fields:
        content = ''
    else:
        content = _clean_content(content, required=not uploaded and not story)
    _assert_can_send(conversation, sender, story=story)
    parent = _resolve_reply_to(conversation, reply_to_id)

    is_first_message = (
        conversation.messages.count() == 0 and conversation.status == 'pending'
    )

    create_kwargs = {
        'conversation': conversation,
        'sender': sender,
        'content': content,
        'reply_to': parent,
    }
    if e2ee_fields:
        create_kwargs.update(
            is_e2ee=True,
            ciphertext=e2ee_fields['ciphertext'],
            e2ee_nonce=e2ee_fields['e2ee_nonce'],
            attachment_nonce=e2ee_fields['attachment_nonce'],
            attachment_meta_cipher=e2ee_fields['attachment_meta_cipher'],
        )
    new_message = Message.objects.create(**create_kwargs)
    if story:
        from network.chat_media import snapshot_story
        snapshot_story(new_message, story)
    if uploaded:
        from network.chat_media import attach_encrypted_upload, attach_upload
        if e2ee_fields:
            attach_encrypted_upload(new_message, uploaded, e2ee_fields.get('attachment_kind'))
        else:
            attach_upload(new_message, uploaded)

    for recipient in conversation.participants.exclude(id=sender.id):
        if conversation.status == 'accepted':
            if story:
                note = f'{sender.username} replied to your status'
            elif uploaded:
                note = f'{sender.username} sent you a file'
            else:
                note = f'{sender.username} sent you a message'
            NotificationService.create(
                recipient=recipient,
                sender=sender,
                notification_type='message',
                message=note,
                metadata={
                    'conversation_id': conversation.id,
                    'message_id': new_message.id,
                    'sender_id': sender.id,
                    **({'story_id': story.id} if story else {}),
                },
            )
        elif is_first_message:
            NotificationService.create(
                recipient=recipient,
                sender=sender,
                notification_type='message_request',
                message=f'{sender.username} wants to message you',
                metadata={
                    'conversation_id': conversation.id,
                    'message_id': new_message.id,
                    'sender_id': sender.id,
                },
            )

    return reload_message(new_message.id)


def edit_conversation_message(user, message, content, e2ee=None):
    if message.sender_id != user.id:
        raise PermissionError('You can only edit your own messages')
    if message.deleted_at:
        raise ValueError('That message was deleted')
    if timezone.now() - message.timestamp > MESSAGE_EDIT_WINDOW:
        raise ValueError('This message can no longer be edited')
    e2ee_fields = _parse_e2ee(e2ee) if e2ee else None
    if e2ee_fields or message.is_e2ee:
        if not e2ee_fields:
            raise ValueError('Encrypted message is incomplete')
        message.content = ''
        message.is_e2ee = True
        message.ciphertext = e2ee_fields['ciphertext']
        message.e2ee_nonce = e2ee_fields['e2ee_nonce']
        message.edited_at = timezone.now()
        message.save(update_fields=['content', 'is_e2ee', 'ciphertext', 'e2ee_nonce', 'edited_at'])
        return reload_message(message.id)
    message.content = _clean_content(content)
    message.edited_at = timezone.now()
    message.save(update_fields=['content', 'edited_at'])
    return reload_message(message.id)


def delete_conversation_message(user, message):
    if message.sender_id != user.id:
        raise PermissionError('You can only delete your own messages')
    if message.deleted_at:
        return message
    message.deleted_at = timezone.now()
    message.content = ''
    message.ciphertext = ''
    message.e2ee_nonce = ''
    message.attachment_nonce = ''
    message.attachment_meta_cipher = ''
    message.save(update_fields=[
        'deleted_at', 'content', 'ciphertext', 'e2ee_nonce',
        'attachment_nonce', 'attachment_meta_cipher',
    ])
    MessageReaction.objects.filter(message=message).delete()
    return reload_message(message.id)


def react_to_message(user, message, reaction_type=None):
    assert_participant(message.conversation, user)
    if message.deleted_at:
        raise ValueError('That message was deleted')
    if reaction_type in (None, '', 'none'):
        MessageReaction.objects.filter(message=message, user=user).delete()
        return reload_message(message.id), None, 'removed'
    if reaction_type not in MESSAGE_REACTION_KEYS:
        raise ValueError('Invalid reaction')
    existing = MessageReaction.objects.filter(message=message, user=user).first()
    if existing and existing.reaction_type == reaction_type:
        existing.delete()
        return reload_message(message.id), None, 'removed'
    added = existing is None
    MessageReaction.objects.update_or_create(
        message=message,
        user=user,
        defaults={'reaction_type': reaction_type},
    )
    message = reload_message(message.id)
    if added and message.sender_id != user.id:
        NotificationService.create(
            recipient=message.sender,
            sender=user,
            notification_type='message',
            message=f'{user.username} reacted to your message',
            metadata={
                'conversation_id': message.conversation_id,
                'message_id': message.id,
                'sender_id': user.id,
            },
        )
    return message, reaction_type, 'set'
