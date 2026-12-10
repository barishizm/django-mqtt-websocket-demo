import json

from channels.generic.websocket import AsyncJsonWebsocketConsumer


class EchoConsumer(AsyncJsonWebsocketConsumer):
    """1.2 – echo + simple broadcast chat room over WebSocket."""
    group = "echo_room"

    async def connect(self):
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        await self.send_json({"type": "info", "text": "connected to /ws/echo/"})

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive_json(self, content, **kwargs):
        text = str(content.get("text", ""))
        await self.send_json({"type": "echo", "text": text})           # only to sender
        await self.channel_layer.group_send(                            # to everyone
            self.group, {"type": "room.message", "text": text})

    async def room_message(self, event):
        await self.send_json({"type": "broadcast", "text": event["text"]})


class MqttFeedConsumer(AsyncJsonWebsocketConsumer):
    """1.3 – pushes every MQTT message received by the server to the browser."""

    async def connect(self):
        await self.channel_layer.group_add("mqtt", self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard("mqtt", self.channel_name)

    async def mqtt_message(self, event):
        await self.send_json(event["event"])
