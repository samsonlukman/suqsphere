from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from network.models import Conversation, ConversationE2EEWrap, UserE2EEKey


def _clean_b64(value, field, max_len):
    text = (value or '').strip()
    if not text or len(text) > max_len:
        raise ValueError(f'Invalid {field}')
    return text


class MyE2EEKeyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        row = UserE2EEKey.objects.filter(user=request.user).first()
        return Response({
            'user_id': request.user.id,
            'public_key': row.public_key if row else None,
        })

    def put(self, request):
        try:
            public_key = _clean_b64(request.data.get('public_key'), 'public_key', 88)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        row, _ = UserE2EEKey.objects.update_or_create(
            user=request.user,
            defaults={'public_key': public_key},
        )
        return Response({'user_id': request.user.id, 'public_key': row.public_key})


class UserE2EEKeyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        row = UserE2EEKey.objects.filter(user_id=user_id).first()
        if not row:
            return Response({'user_id': user_id, 'public_key': None})
        return Response({'user_id': user_id, 'public_key': row.public_key})


class ConversationE2EEView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id):
        conversation = Conversation.objects.filter(pk=conversation_id, participants=request.user).first()
        if not conversation:
            return Response({'error': 'Conversation not found'}, status=status.HTTP_404_NOT_FOUND)
        wraps = ConversationE2EEWrap.objects.filter(conversation=conversation)
        return Response({
            'conversation_id': conversation.id,
            'wraps': [
                {
                    'user_id': w.user_id,
                    'from_user_id': w.from_user_id,
                    'wrapped_key': w.wrapped_key,
                    'nonce': w.nonce,
                }
                for w in wraps
            ],
        })

    def put(self, request, conversation_id):
        conversation = Conversation.objects.filter(pk=conversation_id, participants=request.user).first()
        if not conversation:
            return Response({'error': 'Conversation not found'}, status=status.HTTP_404_NOT_FOUND)
        rows = request.data.get('wraps') or []
        if not isinstance(rows, list) or not rows:
            return Response({'error': 'wraps required'}, status=status.HTTP_400_BAD_REQUEST)
        participant_ids = set(conversation.participants.values_list('id', flat=True))
        saved = []
        for row in rows:
            try:
                user_id = int(row.get('user_id'))
                wrapped_key = _clean_b64(row.get('wrapped_key'), 'wrapped_key', 400)
                nonce = _clean_b64(row.get('nonce'), 'nonce', 64)
            except (TypeError, ValueError) as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
            if user_id not in participant_ids:
                return Response({'error': 'Wrap target is not in this chat'}, status=status.HTTP_400_BAD_REQUEST)
            wrap, _ = ConversationE2EEWrap.objects.update_or_create(
                conversation=conversation,
                user_id=user_id,
                defaults={
                    'from_user': request.user,
                    'wrapped_key': wrapped_key,
                    'nonce': nonce,
                },
            )
            saved.append(wrap)
        return Response({
            'conversation_id': conversation.id,
            'wraps': [
                {
                    'user_id': w.user_id,
                    'from_user_id': w.from_user_id,
                    'wrapped_key': w.wrapped_key,
                    'nonce': w.nonce,
                }
                for w in saved
            ],
        })
