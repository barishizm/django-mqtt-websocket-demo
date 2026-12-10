from django.urls import path

from . import consumers

websocket_urlpatterns = [
    path("ws/echo/", consumers.EchoConsumer.as_asgi()),
    path("ws/mqtt/", consumers.MqttFeedConsumer.as_asgi()),
]
