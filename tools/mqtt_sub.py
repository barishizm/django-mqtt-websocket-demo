"""Command-line subscriber, used to verify what Task 2 publishes.

    python tools/mqtt_sub.py -t "mqtt_project/#"
"""
import argparse

import paho.mqtt.client as mqtt

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="localhost")
ap.add_argument("--port", type=int, default=1883)
ap.add_argument("-t", "--topic", default="#")
ap.add_argument("-n", "--count", type=int, default=0, help="exit after N messages (0 = forever)")
a = ap.parse_args()
got = 0


def on_connect(c, u, f, rc, p=None):
    c.subscribe(a.topic)
    print(f"subscribed to {a.topic}", flush=True)


def on_message(c, u, m):
    global got
    print(f"{m.topic}: {m.payload.decode(errors='replace')}", flush=True)
    got += 1
    if a.count and got >= a.count:
        c.disconnect()


c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.on_connect, c.on_message = on_connect, on_message
c.connect(a.host, a.port)
c.loop_forever()
