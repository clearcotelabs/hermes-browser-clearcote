import json, logging, sys, time
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
for noisy in ("httpx", "urllib3", "websockets"):
    logging.getLogger(noisy).setLevel(logging.WARNING)

import os; sys.path.insert(0, "/opt/hermes")
from browser.session_cloud import get_cloud_provider
p = get_cloud_provider()
print("PROVIDER:", type(p).__name__ if p else None, getattr(p, "name", None), "available:", p.is_available() if p else None)
if p is None or p.name != "clearcote":
    sys.exit("provider not resolved")

import importlib.metadata as m
print("CLEARCOTE SDK:", m.version("clearcote"))

from tools.browser_use_cli import browser_exec
code = '''# Opening a test page
goto_url = globals().get("goto") or globals().get("navigate") or globals().get("open_url")
new_tab("https://example.com") if "new_tab" in globals() else goto_url("https://example.com")
wait_for_load() if "wait_for_load" in globals() else None
print("PAGE", js("JSON.stringify({title: document.title, ua: navigator.userAgent, webdriver: navigator.webdriver, platform: navigator.platform, langs: navigator.languages, tz: Intl.DateTimeFormat().resolvedOptions().timeZone, gpu: (()=>{try{const g=document.createElement('canvas').getContext('webgl');const d=g.getExtension('WEBGL_debug_renderer_info');return g.getParameter(d.UNMASKED_RENDERER_WEBGL)}catch(e){return String(e)}})()})"))
'''
t = time.time()
out = browser_exec(code, task_id="cc-e2e", timeout_s=300)
print("EXEC SECONDS:", round(time.time() - t, 1))
print("EXEC RESULT:", str(out)[:3000])

from browser import session as S
info = {k: v for k, v in S._active_sessions.items()}
for k, v in info.items():
    print("SESSION", k, json.dumps({x: v.get(x) for x in ("bb_session_id", "features", "fallback_from_cloud", "fallback_reason")}, default=str))

from browser import session_lifecycle as L
for k in list(info):
    L.cleanup_single_session(k)
print("CLEANED")
