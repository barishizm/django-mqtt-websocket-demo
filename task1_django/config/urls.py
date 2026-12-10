from django.urls import path

from demo import views

urlpatterns = [
    path("", views.index, name="index"),                 # 1.1 basic page
    path("api/hello/", views.hello, name="hello"),       # 1.1 basic JSON endpoint
    path("websocket/", views.websocket_page, name="websocket"),  # 1.2 WebSocket demo page
    path("mqtt/", views.mqtt_page, name="mqtt"),         # 1.3 live MQTT view page
    path("api/mqtt/messages/", views.mqtt_messages, name="mqtt_messages"),
]
