"""Prints how Webtop's own JS calls a few API endpoints (request body shapes). Public JS, no secrets."""
import re, sys, urllib.request

BASE = "https://webtop.smartschool.co.il"
NAMES = sys.argv[1:] or ["GetHomeWork", "GetPupilLessonsAndHomework", "GetBySubject"]
UA = {"User-Agent": "Mozilla/5.0"}


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "ignore")


html = get(BASE + "/")
srcs = re.findall(r'src="([^"]+\.js)"', html)
seen = 0
for s in srcs:
    js = get(s if s.startswith("http") else BASE + "/" + s.lstrip("/"))
    for n in NAMES:
        for m in list(re.finditer(re.escape(n), js))[:2]:
            a = max(0, m.start() - 90)
            print(f"[{n}] ...{js[a:m.end() + 170]}...\n")
            seen += 1
print("found", seen, "snippets in", len(srcs), "files")
