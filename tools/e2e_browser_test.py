"""End-to-end browser test (Playwright/Chromium). Expects broker on :1883 and Django on :8000.

    python tools/e2e_browser_test.py [outdir]
Drives the real UI: home page, /api/hello/, two WebSocket tabs (echo + broadcast),
and the live MQTT page, then publishes an MQTT message and checks it appears in the browser.
"""
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8000"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "docs")
OUT.mkdir(exist_ok=True)
PUB = Path(__file__).with_name("mqtt_pub.py")
results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name, flush=True)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 900, "height": 600})

    home = ctx.new_page()
    home.goto(BASE + "/")
    check("1.1 home page renders", "Django research server" in home.inner_text("body"))
    home.screenshot(path=str(OUT / "1_home.png"))
    home.click("text=/api/hello/")
    check("1.1 /api/hello/ JSON via link click", "Hello from Django" in home.inner_text("body"))
    home.screenshot(path=str(OUT / "2_hello_json.png"))

    a, c = ctx.new_page(), ctx.new_page()
    for pg in (a, c):
        pg.goto(BASE + "/websocket/")
        pg.wait_for_function("document.getElementById('status').textContent==='connected'")
    check("1.2 both WebSocket tabs connected", True)
    a.fill("#text", "hello from tab A")
    a.click("button")
    a.wait_for_function("document.getElementById('log').innerText.includes('echo: hello from tab A')")
    c.wait_for_function("document.getElementById('log').innerText.includes('broadcast: hello from tab A')")
    check("1.2 echo received by sender", "echo: hello from tab A" in a.inner_text("#log"))
    check("1.2 broadcast received by other tab", "broadcast: hello from tab A" in c.inner_text("#log"))
    a.screenshot(path=str(OUT / "3_websocket_tab_A.png"))
    c.screenshot(path=str(OUT / "4_websocket_tab_B.png"))

    m = ctx.new_page()
    m.goto(BASE + "/mqtt/")
    m.wait_for_function("document.getElementById('status').textContent==='connected'")
    subprocess.run([sys.executable, str(PUB), "-t", "django/demo/hello", "-m", "Hello Django from MQTT"], check=True)
    m.wait_for_function("document.getElementById('log').innerText.includes('Hello Django from MQTT')", timeout=8000)
    check("1.3 MQTT message appears live in browser", "django/demo/hello" in m.inner_text("#log"))
    m.screenshot(path=str(OUT / "5_mqtt_live.png"))
    b.close()

failed = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed else 0)
