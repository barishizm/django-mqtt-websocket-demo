"""Command-line stand-in for MQTTX: publish one message.

    python tools/mqtt_pub.py -t django/demo/hello -m "hi from CLI"
"""
import argparse

import paho.mqtt.client as mqtt

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="localhost")
ap.add_argument("--port", type=int, default=1883)
ap.add_argument("-t", "--topic", required=True)
ap.add_argument("-m", "--message", required=True)
a = ap.parse_args()

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.connect(a.host, a.port)
c.loop_start()
c.publish(a.topic, a.message, qos=1).wait_for_publish()
c.loop_stop()
c.disconnect()
print(f"published to {a.topic}: {a.message}")
