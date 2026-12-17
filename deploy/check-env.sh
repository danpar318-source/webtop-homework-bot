#!/usr/bin/env bash
# Checks the login settings WITHOUT printing the password. Does not contact any website.
python3 - <<'PY'
import os, re
vals = {}
for line in open(os.path.expanduser("~/.homework-bot.env"), encoding="utf-8"):
    m = re.match(r"\s*([^#=\s]+)\s*=(.*)$", line.rstrip("\n"))
    if m:
        vals[m.group(1)] = m.group(2)
u, p = vals.get("MOE_USERNAME", ""), vals.get("MOE_PASSWORD", "")
print("username:", u, "| length", len(u))
print("username chars:", " ".join(f"{c}(U+{ord(c):04X})" for c in u))
print("password length:", len(p))
print("trailing/leading space in username:", u != u.strip(), "| in password:", p != p.strip())
print("password has inner spaces/quotes/non-ascii:",
      any(c.isspace() or c in "\"'" or ord(c) > 126 for c in p.strip()))
print("password first/last char class:", (p[:1].isdigit() and "digit" or "other"), "/", (p[-1:].isalpha() and "letter" or "other"))
print("password shape (d=digit u=UPPER l=lower s=symbol):", "".join("d" if c.isdigit() else "u" if c.isupper() else "l" if c.islower() else "s" for c in p))
for k in ("GREEN_API_INSTANCE", "GREEN_API_TOKEN", "GREEN_API_URL", "GREEN_API_MEDIA_URL", "WA_GROUP_ID"):
    v = vals.get(k, "")
    print(k, "OK" if v and v == v.strip() and '"' not in v and "'" not in v else "CHECK THIS", f"(len {len(v)})")
PY
