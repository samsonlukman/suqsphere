import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404


class ChatConsumer(AsyncWebsocketConsumer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.conversation_id = None
        self.conversation_group_name = None
        self.User = get_user_model()

    async def connect(self):
        try:
            self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
            self.conversation_group_name = f"chat_{self.conversation_id}"
        except KeyError:
            print("❌ WebSocket rejected: 'conversation_id' missing in URL params.")
            await self.close(code=4001)
            return

        if not self.scope["user"].is_authenticated:
            print("❌ WebSocket rejected: user not authenticated")
            await self.close(code=4001)
            return

        is_participant = await self._user_is_participant(
            self.scope["user"].id, self.conversation_id
        )
        if not is_participant:
            print(
                f"❌ WebSocket rejected: user {self.scope['user'].username} "
                f"not in conversation {self.conversation_id}"
            )
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(
            self.conversation_group_name,
            self.channel_name
        )

        await self.accept()
        print(
            f"✅ WebSocket connected for {self.scope['user'].username} "
            f"to conversation {self.conversation_id}"
        )

    async def disconnect(self, close_code):
        print(f"🔌 WebSocket disconnected (code {close_code})")
        await self.channel_layer.group_discard(
            self.conversation_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except (TypeError, json.JSONDecodeError):
            return
        action = data.get('type') or ('chat' if data.get('message') else None)
        user = self.scope['user']

        try:
            if action in ('chat', 'chat_message') or (action is None and data.get('message')):
                new_message = await self.save_message(
                    user,
                    data.get('message'),
                    data.get('reply_to'),
                    data.get('e2ee'),
                )
                payload = await self._serialize(new_message, user)
                payload['event'] = 'chat_message'
                if data.get('temp_id'):
                    payload['temp_id'] = data.get('temp_id')
                await self.channel_layer.group_send(
                    self.conversation_group_name,
                    {'type': 'chat_message', **payload},
                )
                return
            if action == 'edit':
                message = await self._edit_message(
                    user,
                    data.get('message_id'),
                    data.get('content') or data.get('message'),
                    data.get('e2ee'),
                )
                payload = await self._serialize(message, user)
                payload['event'] = 'message_edited'
                await self.channel_layer.group_send(
                    self.conversation_group_name,
                    {'type': 'chat_event', 'payload': payload},
                )
                return
            if action == 'delete':
                message = await self._delete_message(user, data.get('message_id'))
                payload = await self._serialize(message, user)
                payload['event'] = 'message_deleted'
                await self.channel_layer.group_send(
                    self.conversation_group_name,
                    {'type': 'chat_event', 'payload': payload},
                )
                return
            if action == 'react':
                message, my_reaction, status_name = await self._react_message(
                    user, data.get('message_id'), data.get('reaction') or data.get('reaction_type')
                )
                payload = await self._serialize(message, user)
                payload['event'] = 'message_reaction'
                payload['actor_id'] = user.id
                payload['status'] = status_name
                payload['my_reaction'] = my_reaction
                await self.channel_layer.group_send(
                    self.conversation_group_name,
                    {'type': 'chat_event', 'payload': payload},
                )
                return
        except (ValueError, PermissionError) as e:
            await self.send(text_data=json.dumps({'type': 'error', 'error': str(e)}))
            return
        except Exception as e:
            print(f"❌ chat action failed: {e}")
            await self.send(text_data=json.dumps({'type': 'error', 'error': 'Failed to update message'}))

    async def chat_message(self, event):
        payload = {k: v for k, v in event.items() if k != 'type'}
        payload['type'] = payload.get('event') or 'chat_message'
        await self.send(text_data=json.dumps(payload))

    async def chat_event(self, event):
        payload = event.get('payload') or {}
        payload['type'] = payload.get('event') or payload.get('type')
        await self.send(text_data=json.dumps(payload))

    @sync_to_async
    def _user_is_participant(self, user_id, conversation_id):
        from .models import Conversation

        return Conversation.objects.filter(
            pk=conversation_id, participants__id=user_id
        ).exists()

    @sync_to_async
    def save_message(self, user, message, reply_to_id=None, e2ee=None):
        from network.chat_service import send_conversation_message
        from network.models import Conversation

        conversation = get_object_or_404(Conversation, id=self.conversation_id)
        return send_conversation_message(
            conversation, user, message, reply_to_id=reply_to_id, e2ee=e2ee
        )

    @sync_to_async
    def _serialize(self, message, viewer):
        from network.chat_service import serialize_message

        return serialize_message(message, viewer)

    @sync_to_async
    def _edit_message(self, user, message_id, content, e2ee=None):
        from network.chat_service import edit_conversation_message, message_for_participant

        message = message_for_participant(message_id, user)
        if not message or str(message.conversation_id) != str(self.conversation_id):
            raise PermissionError('Message not found')
        return edit_conversation_message(user, message, content, e2ee=e2ee)

    @sync_to_async
    def _delete_message(self, user, message_id):
        from network.chat_service import delete_conversation_message, message_for_participant

        message = message_for_participant(message_id, user)
        if not message or str(message.conversation_id) != str(self.conversation_id):
            raise PermissionError('Message not found')
        return delete_conversation_message(user, message)

    @sync_to_async
    def _react_message(self, user, message_id, reaction_type):
        from network.chat_service import message_for_participant, react_to_message

        message = message_for_participant(message_id, user)
        if not message or str(message.conversation_id) != str(self.conversation_id):
            raise PermissionError('Message not found')
        return react_to_message(user, message, reaction_type)


class AuctionLotConsumer(AsyncWebsocketConsumer):
    """Public live feed for one auction lot. Anonymous viewers can watch bids."""

    async def connect(self):
        self.lot_id = self.scope["url_route"]["kwargs"]["lot_id"]
        self.group_name = f"auction_lot_{self.lot_id}"
        if not await self._lot_exists(self.lot_id):
            await self.close(code=4404)
            return
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        state = await self._snapshot(self.lot_id)
        if state:
            await self.send(text_data=json.dumps({"type": "lot_state", **state}))

    async def disconnect(self, close_code):
        if getattr(self, "group_name", None):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def lot_event(self, event):
        payload = {k: v for k, v in event.items() if k != "type"}
        payload["type"] = "bid"
        await self.send(text_data=json.dumps(payload))

    @sync_to_async
    def _lot_exists(self, lot_id):
        from network.models_auction import AuctionLot

        return AuctionLot.objects.filter(pk=lot_id).exists()

    @sync_to_async
    def _snapshot(self, lot_id):
        from network.auction.present import lot_snapshot
        from network.models_auction import AuctionLot

        lot = AuctionLot.objects.filter(pk=lot_id).first()
        if not lot:
            return None
        return lot_snapshot(lot)


class AuctionFloorConsumer(AsyncWebsocketConsumer):
    """Public live feed for homepage floor rankings. No bidder identities."""

    async def connect(self):
        self.group_name = "auction_floor"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        state = await self._state()
        if state:
            await self.send(text_data=json.dumps({"type": "floor_state", **state}))

    async def disconnect(self, close_code):
        if getattr(self, "group_name", None):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def floor_event(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "bid",
                    "event": event.get("event"),
                    "lot": event.get("lot"),
                }
            )
        )

    @sync_to_async
    def _state(self):
        from network.auction.floor import floor_state

        return floor_state()
