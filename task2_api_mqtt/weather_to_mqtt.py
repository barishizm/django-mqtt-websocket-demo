#!/usr/bin/env python3
"""Task 2 – fetch data from a public REST API, save it as JSON and publish it to MQTT.

API used: Open-Meteo (https://open-meteo.com), a free, key-less weather API that is also
catalogued in public API directories such as any-api.com. Example request:
    https://api.open-meteo.com/v1/forecast?latitude=54.69&longitude=25.28&current_weather=true

Flow:  HTTP GET  ->  JSON on stdout  ->  output.json  ->  MQTT publish (topic, QoS 1)

Examples:
    python weather_to_mqtt.py                                  # Vilnius, broker localhost:1883
    python weather_to_mqtt.py --city Riga --lat 56.95 --lon 24.11
    python weather_to_mqtt.py --no-mqtt                        # only fetch + save
    python weather_to_mqtt.py --host broker.hivemq.com --interval 60   # repeat every 60 s
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt
import requests

API_URL = "https://api.open-meteo.com/v1/forecast"
OUTPUT_FILE = Path(__file__).with_name("output.json")


def fetch_weather(lat: float, lon: float, timeout: float = 10.0) -> dict:
    """Call the API and return the decoded JSON document."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": "true",
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "forecast_days": 1,
    }
    resp = requests.get(API_URL, params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def build_document(city: str, raw: dict) -> dict:
    """Wrap the raw API answer with a little metadata so the MQTT payload is self-describing."""
    return {
        "source": "open-meteo.com",
        "city": city,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "current_weather": raw.get("current_weather"),
        "units": raw.get("current_weather_units"),
        "hourly": raw.get("hourly"),
    }


def save_json(doc: dict, path: Path = OUTPUT_FILE) -> None:
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def publish_mqtt(doc: dict, host: str, port: int, topic: str,
                 username: str | None = None, password: str | None = None) -> None:
    """Publish the full document, plus the 'current' block on a sub-topic, with QoS 1."""
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="weather-publisher")
    if username:
        client.username_pw_set(username, password)
    client.connect(host, port, keepalive=30)
    client.loop_start()
    try:
        info = client.publish(topic, json.dumps(doc), qos=1)
        info.wait_for_publish(timeout=10)
        if not info.is_published():
            raise RuntimeError("MQTT publish was not acknowledged by the broker")
        info2 = client.publish(f"{topic}/current", json.dumps(doc["current_weather"]), qos=1)
        info2.wait_for_publish(timeout=10)
    finally:
        client.loop_stop()
        client.disconnect()


def run_once(args) -> int:
    try:
        raw = fetch_weather(args.lat, args.lon)
    except requests.RequestException as exc:
        print(f"API request failed: {exc}", file=sys.stderr)
        return 1
    doc = build_document(args.city, raw)
    print(json.dumps(doc, indent=2, ensure_ascii=False))         # 1) output as JSON
    save_json(doc)                                                # 2) save to output.json
    print(f"\n[saved] {OUTPUT_FILE}", file=sys.stderr)
    if not args.no_mqtt:                                          # 3) push to MQTT broker
        try:
            publish_mqtt(doc, args.host, args.port, args.topic, args.username, args.password)
            print(f"[mqtt] published to {args.host}:{args.port} topic '{args.topic}'", file=sys.stderr)
        except (OSError, RuntimeError) as exc:
            print(f"MQTT publish failed: {exc}", file=sys.stderr)
            return 2
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--city", default="Vilnius")
    ap.add_argument("--lat", type=float, default=54.6872)
    ap.add_argument("--lon", type=float, default=25.2797)
    ap.add_argument("--host", default="localhost", help="MQTT broker host")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--topic", default="mqtt_project/weather/vilnius")
    ap.add_argument("--username")
    ap.add_argument("--password")
    ap.add_argument("--no-mqtt", action="store_true", help="skip publishing, only fetch and save")
    ap.add_argument("--interval", type=int, default=0, help="repeat every N seconds (0 = run once)")
    args = ap.parse_args()

    if not args.interval:
        return run_once(args)
    try:
        while True:
            run_once(args)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
