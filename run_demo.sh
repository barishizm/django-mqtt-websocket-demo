#!/usr/bin/env bash
# One-command demonstration of Task 1 + Task 2 (starts a local broker, runs everything, stops it).
set -e
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
$PY tools/run_broker.py >/tmp/demo_broker.log 2>&1 & BP=$!
sleep 3
(cd task1_django && $PY manage.py runserver 8000 --noreload >/tmp/demo_django.log 2>&1) & DP=$!
sleep 4
echo "== 1.1 HTTP ==";        curl -s localhost:8000/api/hello/; echo
echo "== 1.3 MQTT -> Django console =="
$PY tools/mqtt_pub.py -t django/demo/test -m "Hello from MQTT client"; sleep 1
grep "\[MQTT\]" /tmp/demo_django.log
echo "== Task 2 ==";          (cd task2_api_mqtt && $PY weather_to_mqtt.py >/dev/null)
echo "output.json written:";  head -8 task2_api_mqtt/output.json
kill $DP $BP 2>/dev/null || true
