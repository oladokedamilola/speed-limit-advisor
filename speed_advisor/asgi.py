import os
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application
import location.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'speed_advisor.settings')

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            location.routing.websocket_urlpatterns
        )
    ),
})
