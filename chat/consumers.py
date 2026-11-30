import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import Message, Room

MAX_MESSAGE_LENGTH = 1000


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        if not self.user.is_authenticated:
            await self.close()
            return

        room_name = self.scope['url_route']['kwargs']['room_name']
        self.room = await self.get_room(room_name)
        # Group names only allow ASCII letters, digits, "-", "_" and ".".
        # Room names can be Persian, so we use the room id instead.
        self.room_group_name = f'chat_{self.room.id}'

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data)
            message = str(data.get('message', '')).strip()
        except (TypeError, ValueError, AttributeError):
            return

        if not message or len(message) > MAX_MESSAGE_LENGTH:
            return

        timestamp = await self.save_message(message)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message,
                'username': self.user.username,
                'timestamp': timestamp,
            },
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'message': event['message'],
            'username': event['username'],
            'timestamp': event['timestamp'],
        }))

    @database_sync_to_async
    def get_room(self, room_name):
        room, _ = Room.objects.get_or_create(name=room_name)
        return room

    @database_sync_to_async
    def save_message(self, content):
        msg = Message.objects.create(user=self.user, room=self.room, content=content)
        return msg.timestamp.isoformat()
