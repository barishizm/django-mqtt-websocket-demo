from django.conf import settings
from django.core.management.base import BaseCommand

from demo import mqtt_client


class Command(BaseCommand):
    help = "Standalone MQTT listener: prints every message published to MQTT_TOPIC (e.g. from MQTTX)."

    def handle(self, *args, **opts):
        client = mqtt_client.build_client()
        self.stdout.write(f"Connecting to {settings.MQTT_HOST}:{settings.MQTT_PORT} ... (Ctrl+C to stop)")
        client.connect(settings.MQTT_HOST, settings.MQTT_PORT, keepalive=30)
        try:
            client.loop_forever()
        except KeyboardInterrupt:
            client.disconnect()
