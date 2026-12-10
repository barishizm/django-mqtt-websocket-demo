# Django / Flask research project – WebSocket and MQTT

Contents: **Task 1** (Django server, WebSocket, MQTT listener) and **Task 2** (API → `output.json` → MQTT).
Tested with Python 3.10, Django 5.2, Channels 4, paho-mqtt 2.

```
mqtt_project/
├── README.md                 ← this document (research, how-to, results, conclusions)
├── requirements.txt
├── run_demo.sh               ← automated demonstration of everything
├── task1_django/             ← Task 1: Django project (config/ + demo/ app)
├── task2_api_mqtt/           ← Task 2: weather_to_mqtt.py + output.json (sample result)
└── tools/                    ← run_broker.py (local broker), mqtt_pub.py (≈MQTTX), mqtt_sub.py
```

## 1. Django vs Flask (short research)

| | Django | Flask |
|---|---|---|
| Philosophy | "Batteries included" full-stack framework | Micro-framework, you pick the parts |
| Included | ORM, migrations, admin, auth, forms, templates, settings, test client | Routing, templating (Jinja2), dev server; everything else = extensions |
| Async / WebSocket | ASGI + **Channels** (official, consumers, channel layers/groups) | Not built in; via extensions (Flask-SocketIO, flask-sock) or ASGI wrappers |
| Project structure | Enforced (project / apps) | Free-form, single file is enough |
| Learning curve | Steeper, but one coherent way | Very gentle start; grows by assembling libraries |
| Best for | Larger apps, admin/DB-heavy sites, teams | Small services, APIs, prototypes, microservices |
| MQTT | No built-in support; use `paho-mqtt` in a background thread / management command | Same – `paho-mqtt` (or Flask-MQTT wrapper) |

**Conclusion of the comparison:** neither framework has native MQTT; in both, MQTT is a plain client library (`paho-mqtt`) running beside the web server. Django gives a more complete, structured path to *WebSockets* (Channels) and to bridging MQTT → WebSocket via channel layers, so it was used for Task 1. Flask would be my choice for a tiny API/microservice such as the Task 2 client, but Task 2 needs no web framework at all.

## 2. Task 1 – Django

### Install & run
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# a broker is needed for 1.3. Use Mosquitto/any broker, or the bundled one:
python tools/run_broker.py                       # terminal 1  (localhost:1883)

cd task1_django
python manage.py runserver 8000                  # terminal 2
```
Open http://localhost:8000/. Broker settings come from environment variables
(`MQTT_HOST`, `MQTT_PORT`, `MQTT_TOPIC`, `MQTT_USERNAME`, `MQTT_PASSWORD`), defaults: `localhost`, `1883`, `django/demo/#`.

### 1.1 Basic Django web server
`config/settings.py`, `config/urls.py`, `demo/views.py`. Pages: `/` (home) and `/api/hello/` (JSON).
No database is configured because none is needed. Adding `daphne` to `INSTALLED_APPS` makes `runserver` an ASGI server, so HTTP and WebSocket share one port.

### 1.2 Django server + WebSocket example
`config/asgi.py` routes WebSocket traffic to `demo/routing.py` → `demo/consumers.py` (`EchoConsumer`, Django Channels).
Open http://localhost:8000/websocket/ in **two browser tabs**: a message is echoed to the sender and broadcast to every connected tab (channel-layer group).

### 1.3 Django MQTT listener that prints MQTTX messages
`demo/mqtt_client.py` starts a `paho-mqtt` client in a background thread when the server starts (`demo/apps.py`).
It subscribes to `django/demo/#` and **prints every message to the Django console**. Additionally each message is stored (`/api/mqtt/messages/`) and pushed over WebSocket to the live page http://localhost:8000/mqtt/.

**Demonstration with MQTTX**
1. MQTTX → *New Connection*: Host `localhost`, Port `1883`, MQTT v3.1.1 / v5, no auth → *Connect*.
2. Publish: topic `django/demo/hello`, payload `Hello Django`.
3. Django console shows:
   ```
   [MQTT] connected to localhost:1883, subscribing to 'django/demo/#'
   [MQTT] topic=django/demo/hello  payload=Hello Django
   ```
Without MQTTX: `python tools/mqtt_pub.py -t django/demo/hello -m "Hello Django"`.
Standalone variant (no web server): `python manage.py mqtt_listen`.
If the broker runs on another machine/public broker (e.g. `broker.hivemq.com`), start with `MQTT_HOST=broker.hivemq.com MQTT_TOPIC='my/unique/topic/#' python manage.py runserver`.

### Test evidence (automated run)
```
A got: {"type": "echo", "text": "hello websocket"}  +  {"type": "broadcast", "text": "hello websocket"}
B got: {"type": "broadcast", "text": "hello websocket"}          # second client receives the broadcast
[MQTT] topic=django/demo/test  payload=Hello from MQTTX-like client     # Django console
WS feed: {"topic": "django/demo/test", "payload": "Hello from MQTTX-like client", ...}
```

### macOS one-click launchers (tested on the Mac)
* `start_demo.command` – double-click in Finder: creates `venv_mac`, installs requirements, starts the broker (tcp 1883, ws 8083, wss 8084) and Django (8000). Logs: `run_logs/`.
* `run_task2.command` – double-click: runs Task 2 against the running broker.
* MQTTX Web (https://mqttx.app/web-client) only allows `wss://` from its https page. Connect with: `wss://`, host `localhost`, port `8084`, path `/mqtt`, MQTT 3.1.1. The broker uses a self-signed development certificate (not committed; create it with `tools/make_cert.sh`, valid 30 days; without it the broker simply runs without the wss listener): open `https://localhost:8084` once and accept the browser warning. Some browsers (e.g. Brave) also ask to allow a website to access `localhost`.
* Verified on the Mac: MQTTX Web → topic `django/demo/hello` → printed in the Django console and shown live on `/mqtt/`; Task 2 output received in MQTTX on `mqtt_project/#`.

### Browser end-to-end test
`tools/e2e_browser_test.py` (Playwright + Chromium, `pip install playwright && playwright install chromium`) drives the real UI:
home page, JSON link, two WebSocket tabs (echo + broadcast) and the live MQTT page fed by a real MQTT publish.
Result: 6/6 checks passed in 3 consecutive runs; screenshots are in `docs/`. Run with broker and Django already started: `python tools/e2e_browser_test.py docs`.

## 3. Task 2 – API → JSON → file → MQTT

`task2_api_mqtt/weather_to_mqtt.py`
* **API:** Open-Meteo (`api.open-meteo.com`) – a free API without key, from the public-API catalogue family of any-api.com (own selection allowed by the task; any-api.com itself is only an index of APIs and several of its APIs need keys).
* **Output as JSON:** the document is printed to stdout and **saved to `output.json`** (a real sample from the test run is included).
* **MQTT:** the same document is published (QoS 1) to `mqtt_project/weather/vilnius`; the `current_weather` block is also published to `mqtt_project/weather/vilnius/current`.

```bash
cd task2_api_mqtt
python weather_to_mqtt.py                                    # Vilnius → localhost:1883
python weather_to_mqtt.py --city Riga --lat 56.95 --lon 24.11 --topic mqtt_project/weather/riga
python weather_to_mqtt.py --no-mqtt                          # fetch + save only
python weather_to_mqtt.py --interval 60                      # repeat every minute
python ../tools/mqtt_sub.py -t "mqtt_project/#"              # (other terminal) watch the data
```
Options: `--host --port --username --password --topic --lat --lon --city --interval --no-mqtt`.
Exit codes: `0` ok, `1` API error, `2` MQTT error (the file is still written first).
In MQTTX you can subscribe to `mqtt_project/#` to see the same messages.

Code structure: `fetch_weather()` (HTTP + validation via `raise_for_status`) → `build_document()` (adds metadata) → `save_json()` → `publish_mqtt()`.

Observed subscriber output:
```
mqtt_project/weather/vilnius: {"source": "open-meteo.com", "city": "Vilnius", "fetched_at": "...", "current_weather": {"temperature": 0.2, "windspeed": 14.8, ...}, ...}
mqtt_project/weather/vilnius/current: {"time": "2026-12-10T11:15", "temperature": 0.2, "windspeed": 14.8, "winddirection": 189, ...}
```

## 4. Summary and conclusions
* A working Django server serves HTTP and WebSocket from one ASGI process; MQTT messages sent from MQTTX are printed in the console and also streamed live to browsers.
* Combining MQTT with a web framework is straightforward when the MQTT client runs in its own thread (`loop_start`) and hands data to the web side through a thread-safe bridge (here: Channels `group_send` via `async_to_sync`).
* Task 2 shows the full pipeline REST API → JSON file → MQTT, with timeouts, error handling and distinct exit codes.
* Django is heavier but gives structure and first-class WebSocket support; Flask is lighter and ideal for small API/glue code. For IoT-style data flow the decisive part is the broker + topic design, not the framework.
* Limitations / next steps: in-memory channel layer (use Redis for several processes), no authentication/TLS on the demo broker (use `MQTT_USERNAME/PASSWORD` and port 8883 in production), message history is not persisted (add a Django model if needed).
