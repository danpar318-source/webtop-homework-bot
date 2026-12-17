#!/usr/bin/env bash
# Prints the API probe results briefly; masks long numbers/tokens.
F="${DEBUG_DIR:-$HOME/homework-debug}/api_probe.json"
python3 - "$F" <<'PY'
import json, re, sys
for r in json.load(open(sys.argv[1], encoding="utf-8")):
    t = json.dumps(r["body"], ensure_ascii=False)
    t = re.sub(r"\d{6,}", "<num>", t)
    t = re.sub(r"[A-Za-z0-9+/=_-]{24,}", "<tok>", t)
    n = 900 if "assignmentsHomework" in r["path"] else 200
    print(r["path"].split("/")[-1], r["status"], len(t), t[:n])
    print()
PY
