#!/bin/bash
# macOS: double-click to run Task 2 (fetch API -> output.json -> publish to local MQTT broker).
# The broker must be running (start_demo.command).
cd "$(dirname "$0")"
mkdir -p run_logs
exec > >(tee run_logs/task2.log) 2>&1
. venv_mac/bin/activate || { echo "run start_demo.command first (creates venv_mac)"; exit 1; }
cd task2_api_mqtt
python weather_to_mqtt.py > run_stdout.json
echo "exit code: $?"
echo "output.json: $(wc -c < output.json) bytes, city=$(python -c 'import json;print(json.load(open("output.json"))["city"])')"
