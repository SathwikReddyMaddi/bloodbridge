import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
from django.core.asgi import get_asgi_application

http = get_asgi_application()
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.routing import ProtocolTypeRouter
from channels.security.websocket import AllowedHostsOriginValidator
from channels.db import database_sync_to_async
from rest_framework_simplejwt.authentication import JWTAuthentication
import asyncio


class Inbox(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()
        self.timer = asyncio.get_running_loop().call_later(
            10, lambda: asyncio.create_task(self.close())
        )

    async def receive(self, text_data=None, bytes_data=None):
        if hasattr(self, "group"):
            return await self.close()
        auth = JWTAuthentication()
        try:
            token = auth.get_validated_token(text_data)
            user = await database_sync_to_async(auth.get_user)(token)
        except Exception:
            return await self.close()
        self.timer.cancel()
        self.group = f"user{user.pk}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        self.timer = asyncio.get_running_loop().call_later(
            300, lambda: asyncio.create_task(self.close())
        )

    async def update(self, event):
        await self.send("update")

    async def disconnect(self, code):
        self.timer.cancel()
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)


application = ProtocolTypeRouter(
    {"http": http, "websocket": AllowedHostsOriginValidator(Inbox.as_asgi())}
)
