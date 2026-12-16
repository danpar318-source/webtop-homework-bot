"""Hebrew WhatsApp message text."""
from datetime import date, datetime

DAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]  # Python weekday()


def heb_date(iso: str) -> str:
    if not iso:
        return ""
    d = date.fromisoformat(iso[:10])
    return f"יום {DAYS[d.weekday()]}, {d.strftime('%d/%m/%Y')}"


def task_message(t) -> str:
    lines = [f"📚 *{t.subject}*"]
    if t.title:
        lines.append(f"*{t.title}*")
    if t.given:
        lines.append(f"🗓️ ניתן: {heb_date(t.given)}")
    if t.topic:
        lines.append(f"📝 נושא: {t.topic}")
    if t.description and t.description != t.title:
        lines.append(t.description)
    if t.due:
        due = f"⏰ להגשה: {heb_date(t.due)}"
        if t.due_lesson:
            due += f" • שיעור {t.due_lesson}"
        lines.append(due)
    if t.teacher:
        lines.append(f"👩‍🏫 {t.teacher}")
    if t.files:
        lines.append(f"📎 {len(t.files)} קבצים מצורפים בהודעות הבאות")
    return "\n".join(lines)


def none_message(now: datetime, text: str) -> str:
    return f"✅ {text}\n{heb_date(now.date().isoformat())}"
