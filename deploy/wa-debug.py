"""Shows (safely) what Green API returns for recent messages. Prints no message content beyond 3 chars."""
import os, sys, time
import requests

def env(k): return os.environ[k].strip()
base = env("GREEN_API_URL").rstrip("/") + f"/waInstance{env('GREEN_API_INSTANCE')}"
tok = env("GREEN_API_TOKEN")

def get(method, **params):
    r = requests.get(f"{base}/{method}/{tok}", params=params, timeout=60)
    return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:200])

st, s = get("getWaSettings"); wid = s.get("wid", "") if isinstance(s, dict) else ""
print("wid:", (wid[:5] + "..." + wid[-8:]) if wid else s)
for method in ("lastOutgoingMessages", "lastIncomingMessages"):
    st, msgs = get(method, minutes=1440)
    print(f"\n{method}: HTTP {st}", "count:", len(msgs) if isinstance(msgs, list) else msgs)
    if isinstance(msgs, list):
        for m in msgs[-8:]:
            text = m.get("textMessage") or (m.get("extendedTextMessage") or {}).get("text") or ""
            cid = m.get("chatId", "")
            print(" ", time.strftime("%H:%M", time.localtime(int(m.get("timestamp", 0)))),
                  "self" if cid == wid else cid[:6] + "..", m.get("type"), m.get("typeMessage"),
                  "len", len(text), "start", repr(text[:3]))
