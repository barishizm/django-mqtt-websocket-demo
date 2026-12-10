import os
import sys

from django.apps import AppConfig


def _should_autostart_mqtt() -> bool:
    """Start the MQTT subscriber only in the process that actually serves requests."""
    if os.environ.get("MQTT_AUTOSTART") == "0":
        return False
    argv = " ".join(sys.argv)
    if "runserver" in argv:
        # runserver with autoreload spawns a child with RUN_MAIN=true; with --noreload there is one process
        return os.environ.get("RUN_MAIN") == "true" or "--noreload" in argv
    return "daphne" in argv or "uvicorn" in argv


class DemoConfig(AppConfig):
    name = "demo"

    def ready(self):
        if _should_autostart_mqtt():
            from . import mqtt_client
            mqtt_client.start()
