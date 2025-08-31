import json
from channels.generic.websocket import AsyncWebsocketConsumer
from .models import SpeedLimitRecord, RoadSegment

class AdvisoryConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.session_id = self.scope['url_route']['kwargs']['session_id']
        self.group_name = f"advisory_{self.session_id}"
        
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def send_advisory(self, event):
        """Receive advisory data from backend and send to WebSocket"""
        await self.send(text_data=json.dumps(event['data']))
