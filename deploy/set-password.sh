#!/usr/bin/env bash
# Sets MOE_PASSWORD in ~/.homework-bot.env without showing it on screen.
# Type it twice (nothing is echoed). Prints only its length and shape (d=digit u=UPPER l=lower s=symbol).
ENV="$HOME/.homework-bot.env"
read -r -s -p "MoE password: " p1; echo
read -r -s -p "Again: " p2; echo
if [ "$p1" != "$p2" ]; then echo "NOT THE SAME - nothing changed"; exit 1; fi
if [ -z "$p1" ]; then echo "empty - nothing changed"; exit 1; fi
P="$p1" ENV_FILE="$ENV" python3 - <<'PY'
import os, re
p = os.environ["P"]; f = os.environ["ENV_FILE"]
lines = open(f, encoding="utf-8").read().splitlines() if os.path.exists(f) else []
lines = [l for l in lines if not l.startswith("MOE_PASSWORD=")] + ["MOE_PASSWORD=" + p]
open(f, "w", encoding="utf-8").write("\n".join(lines) + "\n")
shape = "".join("d" if c.isdigit() else "u" if c.isupper() else "l" if c.islower() else "s" for c in p)
print("saved. length:", len(p), "| shape:", shape)
PY
chmod 600 "$ENV"
