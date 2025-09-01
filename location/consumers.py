import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from datetime import datetime

from .models import DriverSession, LocationRecord
from speed_limits.services import get_speed_limit_for_point

class LiveDriveConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.session_id = self.scope['url_route']['kwargs']['session_id']
        self.group_name = f'live_drive_{self.session_id}'

        # Join group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        # Leave group
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        """
        Receive GPS data from frontend:
        {
            "lat": float,
            "lon": float,
            "speed": float
        }
        """
        data = json.loads(text_data)
        lat = data.get("lat")
        lon = data.get("lon")
        speed = data.get("speed", 0)

        if lat is None or lon is None:
            return

        # Fetch speed limit for point
        speed_limit, metadata = await database_sync_to_async(get_speed_limit_for_point)(lat, lon)

        # Advisory logic: add tolerance buffer
        buffer_kmh = 5
        alert = False
        if speed_limit is not None and speed > speed_limit + buffer_kmh:
            alert = True

        # Store location record
        await database_sync_to_async(self.store_location)(lat, lon, speed, alert)

        # Send update back to group
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'send_advisory',
                'data': {
                    'lat': lat,
                    'lon': lon,
                    'driver_speed': speed,
                    'speed_limit': speed_limit,
                    'alert': alert
                }
            }
        )

    async def send_advisory(self, event):
        # Send data to WebSocket
        await self.send(text_data=json.dumps(event['data']))

    def store_location(self, lat, lon, speed, alert):
        """
        Save location in DB and increment alerts if necessary
        """
        try:
            session = DriverSession.objects.get(pk=self.session_id)
        except DriverSession.DoesNotExist:
            session = DriverSession.objects.create(id=self.session_id)

        LocationRecord.objects.create(
            driver_session=session,
            latitude=lat,
            longitude=lon,
            speed_kmh=speed
        )

        if alert:
            session.total_alerts += 1
            session.save()
