import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.urls import re_path

from location.consumers import LiveDriveConsumer

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "speed_advisor.settings")

django_asgi_app = get_asgi_application()

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter([
            re_path(r"^ws/live_drive/(?P<session_id>\d+)/$", LiveDriveConsumer.as_asgi()),
        ])
    ),
})






# import os
# from django.core.asgi import get_asgi_application
# from channels.routing import ProtocolTypeRouter, URLRouter
# from channels.auth import AuthMiddlewareStack
# import location.routing

# os.environ.setdefault("DJANGO_SETTINGS_MODULE", "speed_advisor.settings")

# application = ProtocolTypeRouter({
#     "http": get_asgi_application(),
#     "websocket": AuthMiddlewareStack(
#         URLRouter(location.routing.websocket_urlpatterns)
#     ),
# })



