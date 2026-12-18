"""Webtop homework -> WhatsApp group.

Runs often from GitHub Actions (cron is UTC and can be late), and decides by
Israel time what is due today:
  CHECK_SLOTS  (default 12:00,13:30) - fetch tasks, send the ones not sent yet
  NONE_AT      (default 14:00)       - one last fetch; if nothing was sent today,
                                       send the "no homework" message
State (what was sent) lives in state.json, committed back by the workflow.
"""
import argparse
import json
import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import format as fmt
from .whatsapp import GreenApi

TZ = ZoneInfo("Asia/Jerusalem")
STATE_FILE = Path(os.environ.get("STATE_FILE", "state.json"))
# Python weekday(): Mon=0 ... Sun=6. Default: Sunday-Friday.
SCHOOL_DAYS = {int(d) for d in os.environ.get("SCHOOL_DAYS", "6,0,1,2,3,4").split(",")}
CHECK_SLOTS = [s.strip() for s in os.environ.get("CHECK_SLOTS", "12:00,13:30").split(",") if s.strip()]
NONE_AT = os.environ.get("NONE_AT", "14:00").strip()
GIVE_UP_AT = os.environ.get("GIVE_UP_AT", "17:00").strip()  # don't send stale slots after this
NONE_TEXT = os.environ.get("NONE_TEXT", "אין שיעורי בית להיום")

log = logging.getLogger("bot")


def hm(s: str):
    h, m = s.split(":")
    return int(h), int(m)


def at(day: datetime, s: str) -> datetime:
    h, m = hm(s)
    return day.replace(hour=h, minute=m, second=0, microsecond=0)


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"sent": {}, "days": {}}


def save_state(state: dict) -> None:
    # keep 60 days of history
    cutoff = (datetime.now(TZ) - timedelta(days=60)).date().isoformat()
    state["sent"] = {k: v for k, v in state["sent"].items() if v >= cutoff}
    state["days"] = {k: v for k, v in state["days"].items() if k >= cutoff}
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def send_tasks(wa: GreenApi, chat: str, tasks: list, state: dict, today: str, dry: bool) -> int:
    first_run = not state["sent"]
    count = 0
    for t in sorted(tasks, key=lambda t: (t.given or "", t.subject)):
        if t.key in state["sent"]:
            continue
        # First run ever: don't flood the group with old tasks, only today's.
        if first_run and t.given and t.given < today:
            state["sent"][t.key] = today
            log.info("seed (not sent, old): %s", t.key)
            continue
        text = fmt.task_message(t)
        log.info("NEW task %s\n%s", t.key, text)
        if not dry:
            wa.send_text(chat, text)
            for f in t.files:
                data = f.download()
                wa.send_file(chat, data, f.name, caption=f"📎 {t.subject}")
        state["sent"][t.key] = today
        count += 1
    return count


def is_due(now: datetime, state: dict) -> bool:
    if now.weekday() not in SCHOOL_DAYS or now > at(now, GIVE_UP_AT):
        return False
    done = state["days"].get(now.date().isoformat(), {}).get("slots", [])
    return any(at(now, s) <= now and s not in done for s in CHECK_SLOTS + [NONE_AT])


def run(force: bool, dry: bool, discover: bool) -> int:
    now = datetime.now(TZ)
    today = now.date().isoformat()
    state = load_state()
    day = state["days"].setdefault(today, {"slots": [], "sent": 0, "none_sent": False})

    from .webtop import fetch_tasks  # lazy: playwright only when needed
    if discover:
        tasks = fetch_tasks(discover=True)
        for t in tasks:
            print(fmt.task_message(t), "\n  files:", [f.name for f in t.files], "\n")
        return 0

    if now.weekday() not in SCHOOL_DAYS and not force:
        log.info("not a school day (%s)", now.strftime("%A"))
        return 0

    due = [s for s in CHECK_SLOTS if at(now, s) <= now and s not in day["slots"]]
    none_due = at(now, NONE_AT) <= now and NONE_AT not in day["slots"]
    if now > at(now, GIVE_UP_AT) and not force:
        due, none_due = [], False
    if not (due or none_due or force):
        log.info("nothing due at %s (done: %s)", now.strftime("%H:%M"), day["slots"])
        return 0

    wa = None if dry else GreenApi()
    chat = os.environ.get("WA_GROUP_ID", "").strip()
    if not dry:
        if not chat:
            log.error("WA_GROUP_ID secret is missing")
            return 2
        st = wa.state()
        if st != "authorized":
            log.error("Green API instance is not connected (state=%s). Scan the QR again.", st)
            return 3

    from . import webtop as _wt
    _wt.KNOWN.update(state["sent"].keys())
    try:
        tasks = fetch_tasks()
    except Exception as e:  # noqa: BLE001
        log.error("fetch failed: %s", str(e)[:300])
        if not dry and not day.get("alert_sent"):
            try:
                wa.send_text(wa.own_id(), "🔑 בוט שיעורי הבית לא הצליח להתחבר ל-Webtop. "
                             "כדי לתקן: התחבר ל-Webtop, העתק את ה-webToken, ושלח לעצמך כאן הודעה: WT:<ה-token>")
                day["alert_sent"] = True
                save_state(state)
            except Exception as e2:  # noqa: BLE001
                log.error("alert failed: %s", e2)
        return 4
    log.info("fetched %d task(s)", len(tasks))
    n = send_tasks(wa, chat, tasks, state, today, dry)
    day["sent"] += n
    day["slots"] += due

    if none_due:
        # "no homework" message disabled at the user's request (2026-12-17); log only.
        if day["sent"] == 0 and not day["none_sent"]:
            log.info("no homework today (no message sent, by design)")
            day["none_sent"] = True
        day["slots"].append(NONE_AT)

    if not dry:
        save_state(state)
    return 0


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser()
    p.add_argument("--force", action="store_true", help="check now, regardless of time/day")
    p.add_argument("--dry-run", action="store_true", help="don't send, don't save state")
    p.add_argument("--discover", action="store_true", help="login, dump raw API data, print tasks")
    p.add_argument("--list-groups", action="store_true", help="print WhatsApp groups and their ids")
    p.add_argument("--test-message", action="store_true", help="send a test message to the group")
    p.add_argument("--keepalive", action="store_true", help="touch the Webtop session only (no sending)")
    p.add_argument("--check-due", action="store_true", help="print due=true/false (for the workflow)")
    a = p.parse_args()
    if a.check_due:
        due = is_due(datetime.now(TZ), load_state())
        print(f"due={'true' if due else 'false'}")
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a") as f:
                f.write(f"due={'true' if due else 'false'}\n")
        return 0
    if a.test_message:
        GreenApi().send_text(os.environ["WA_GROUP_ID"].strip(), "🤖 בדיקה: בוט שיעורי הבית מחובר")
        return 0
    if a.list_groups:
        for g in GreenApi().groups():
            print(f"{g.get('id')}  {g.get('name')}")
        return 0
    if a.keepalive:
        from . import webtop as _wt
        _wt.KNOWN.update(load_state().get("sent", {}).keys())
        try:
            _wt.fetch_tasks()
            log.info("keepalive ok")
            return 0
        except Exception as e:  # noqa: BLE001
            log.error("keepalive failed: %s", e)
            return 4
    return run(a.force, a.dry_run, a.discover)


if __name__ == "__main__":
    sys.exit(main())
