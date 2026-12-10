"""MQTT subscriber that lives inside the Django process.

* prints every received message to the console (task 1.3)
* keeps the last messages in memory (JSON endpoint /api/mqtt/messages/)
* forwards each message to the WebSocket group "mqtt" (live page /mqtt/)
"""
import json
import logging
from collections import deque
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings

log = logging.getLogger("mqtt")

MESSAGES = deque(maxlen=100)
_client = None


def make_event(msg) -> dict:
    try:
        payload = msg.payload.decode("utf-8")
    except UnicodeDecodeError:
        payload = msg.payload.hex()
    return {
        "topic": msg.topic,
        "payload": payload,
        "qos": msg.qos,
        "retain": bool(msg.retain),
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        print(f"[MQTT] connected to {settings.MQTT_HOST}:{settings.MQTT_PORT}, "
              f"subscribing to '{settings.MQTT_TOPIC}'", flush=True)
        client.subscribe(settings.MQTT_TOPIC)
    else:
        print(f"[MQTT] connection refused: {reason_code}", flush=True)


def on_message(client, userdata, msg):
    event = make_event(msg)
    # ---- the actual requirement: print what MQTTX sent ----
    print(f"[MQTT] topic={event['topic']!s}  payload={event['payload']!s}", flush=True)
    MESSAGES.append(event)
    layer = get_channel_layer()
    if layer is not None:
        try:
            async_to_sync(layer.group_send)("mqtt", {"type": "mqtt.message", "event": event})
        except Exception:  # never let a websocket problem kill the MQTT thread
            log.exception("could not forward message to websocket group")


def build_client() -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="django-mqtt-listener")
    if settings.MQTT_USERNAME:
        client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    return client


def start():
    """Connect in a background thread (non-blocking, auto-reconnect)."""
    global _client
    if _client is not None:
        return
    _client = build_client()
    try:
        _client.connect_async(settings.MQTT_HOST, settings.MQTT_PORT, keepalive=30)
        _client.loop_start()
    except Exception as exc:
        print(f"[MQTT] could not start client: {exc}", flush=True)
