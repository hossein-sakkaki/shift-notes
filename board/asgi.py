import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "board.settings")

from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application
from django.urls import path


class Updates(AsyncJsonWebsocketConsumer):
    groups = ("board",)

    async def connect(self):
        await self.accept()
        await self.send_json({"event": "sync"})

    async def board_changed(self, event):
        await self.send_json({"event": "refresh", "id": event["id"]})


application = ProtocolTypeRouter(
    {
        "http": get_asgi_application(),
        "websocket": AllowedHostsOriginValidator(
            URLRouter([path("updates/", Updates.as_asgi())])
        ),
    }
)
