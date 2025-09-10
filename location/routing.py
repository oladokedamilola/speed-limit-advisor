# location/routing.py
from django.urls import re_path
from .consumers import LiveDriveConsumer

websocket_urlpatterns = [
    re_path(r"ws/live_drive/(?P<session_id>\d+)/$", LiveDriveConsumer.as_asgi()),
]
# End of location/routing.py