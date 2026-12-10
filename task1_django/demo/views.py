from datetime import datetime, timezone

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render

from . import mqtt_client


def index(request):
    return render(request, "demo/index.html", {"mqtt_topic": settings.MQTT_TOPIC})


def hello(request):
    return JsonResponse({
        "message": "Hello from Django",
        "server_time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })


def websocket_page(request):
    return render(request, "demo/websocket.html")


def mqtt_page(request):
    return render(request, "demo/mqtt.html", {
        "host": settings.MQTT_HOST, "port": settings.MQTT_PORT, "topic": settings.MQTT_TOPIC})


def mqtt_messages(request):
    return JsonResponse({"messages": list(mqtt_client.MESSAGES)})
