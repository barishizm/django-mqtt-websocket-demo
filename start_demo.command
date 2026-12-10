#!/bin/bash
# macOS: double-click to start broker (tcp 1883 + websocket 8083) and Django (8000).
cd "$(dirname "$0")"
mkdir -p run_logs
LOG=run_logs/start.log
exec > >(tee "$LOG") 2>&1
echo "== start_demo $(date)"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v $c >/dev/null 2>&1 && $c -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then PY=$c; break; fi
done
if [ -z "$PY" ]; then echo "ERROR: Python 3.10+ not found (found: $(python3 --version 2>&1))"; read -p "press enter"; exit 1; fi
echo "using $($PY --version) at $(command -v $PY)"
if [ ! -x venv_mac/bin/python ]; then $PY -m venv venv_mac || exit 1; fi
. venv_mac/bin/activate
pip install -q -r requirements.txt || { echo "ERROR: pip install failed"; read -p "press enter"; exit 1; }
echo "deps ok"
for port in 1883 8000 8083 8084; do lsof -ti tcp:$port | xargs kill 2>/dev/null; done
python tools/run_broker.py > run_logs/broker.log 2>&1 &
BP=$!
sleep 3
trap 'kill $BP 2>/dev/null' EXIT
echo "READY: broker tcp:1883 ws:8083 wss:8084, Django http://localhost:8000  (Ctrl+C to stop)"
cd task1_django && python manage.py runserver 8000 --noreload 2>&1 | tee ../run_logs/django.log
