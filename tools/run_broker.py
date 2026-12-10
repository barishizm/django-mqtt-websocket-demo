"""Tiny local MQTT broker (pure Python, amqtt) for testing without installing Mosquitto.

    python tools/run_broker.py            # listens on 0.0.0.0:1883
MQTTX can connect to localhost:1883 (MQTT over TCP, no auth).
"""
import asyncio
import logging
from pathlib import Path

from amqtt.broker import Broker

CERTS = Path(__file__).with_name("certs")  # self-signed localhost cert, development only

CONFIG = {
    "listeners": {
        "default": {"type": "tcp", "bind": "0.0.0.0:1883"},
        "ws": {"type": "ws", "bind": "0.0.0.0:8083"},  # MQTT over WebSocket
    },
    "sys_interval": 0,
    "auth": {"allow-anonymous": True, "plugins": ["auth_anonymous"]},
    "topic-check": {"enabled": False},
}


def build_config():
    """Add the wss listener only when a development certificate exists (see tools/make_cert.sh)."""
    cfg = {**CONFIG, "listeners": dict(CONFIG["listeners"])}
    crt, key = CERTS / "localhost.crt", CERTS / "localhost.key"
    if crt.exists() and key.exists():
        cfg["listeners"]["wss"] = {"type": "ws", "bind": "0.0.0.0:8084", "ssl": True,
                                   "certfile": str(crt), "keyfile": str(key)}
    else:
        print("note: no tools/certs/localhost.crt -> wss:8084 disabled (run tools/make_cert.sh to enable)", flush=True)
    return cfg


async def main():
    cfg = build_config()
    broker = Broker(cfg)
    await broker.start()
    print("MQTT broker running (Ctrl+C to stop):", ", ".join(cfg["listeners"]), flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await broker.shutdown()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
