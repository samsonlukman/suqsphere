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
        text_data_json = json.loads(text_data)
        message = text_data_json.get('message')

        if not message:
            print("⚠️ Empty message received, skipping.")
            return

        try:
            new_message = await self.save_message(self.scope['user'], message)
        except (ValueError, PermissionError) as e:
            await self.send(text_data=json.dumps({'type': 'error', 'error': str(e)}))
            return
        except Exception as e:
            print(f"❌ save_message failed: {e}")
            await self.send(text_data=json.dumps({'type': 'error', 'error': 'Failed to send message'}))
            return

        # Broadcast to group
        await self.channel_layer.group_send(
            self.conversation_group_name,
            {
                'type': 'chat_message',
                'id': new_message.id,
                'sender': {
                    'id': self.scope['user'].id,
                    'username': self.scope['user'].username,
                    'profile_pics': str(self.scope['user'].profile_pics)
                    if getattr(self.scope['user'], "profile_pics", None) else None,
                },
                'content': new_message.content,
                'timestamp': new_message.timestamp.isoformat(),
            }
        )

    async def chat_message(self, event):
        """Send message event to WebSocket"""
        await self.send(text_data=json.dumps(event))

    @sync_to_async
    def _user_is_participant(self, user_id, conversation_id):
        from .models import Conversation

        return Conversation.objects.filter(
            pk=conversation_id, participants__id=user_id
        ).exists()

    @sync_to_async
    def save_message(self, user, message):
        from network.chat_service import send_conversation_message
        from network.models import Conversation

        conversation = get_object_or_404(Conversation, id=self.conversation_id)
        return send_conversation_message(conversation, user, message)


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
