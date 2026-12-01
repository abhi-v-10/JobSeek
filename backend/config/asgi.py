import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django_application = get_asgi_application()

from .middleware import JWTAuthMiddlewareStack
from apps.messaging.routing import websocket_urlpatterns
from channels.security.websocket import OriginValidator
from django.conf import settings

application = ProtocolTypeRouter({
    "http": django_application,
    "websocket": OriginValidator(JWTAuthMiddlewareStack(
        URLRouter(
            websocket_urlpatterns
        )
    ), settings.CORS_ALLOWED_ORIGINS),
})
