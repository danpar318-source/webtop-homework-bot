"""Find homework tasks in Webtop's API responses.

Webtop's API is undocumented. We let the real web app load its own homework
views (dashboard + "מטלות ושיעורי בית") and capture every JSON response it gets,
then pick out records that look like homework tasks. Field names are matched
from candidate lists; the raw responses are saved to debug/ so the mapping can
be tightened after a real run.
"""
import hashlib
import json
import logging
import re
from typing import Any, Callable, Dict, Iterable, List

from .webtop import Task, TaskFile, _debug

log = logging.getLogger(__name__)

K_SUBJECT = ["subjectName", "subject", "professionName", "lessonName", "studyGroupName", "groupName"]
K_TITLE = ["title", "taskTitle", "homeworkTitle", "name", "assignmentName"]
K_DESC = ["homework", "homeWork", "description", "content", "text", "remarks", "taskDescription", "homeworkText"]
K_TOPIC = ["lessonTopic", "topic", "lessonSubject", "lessonContent", "subjectTopic"]
K_TEACHER = ["teacherName", "teacher", "teacherFullName", "createdByName"]
K_GIVEN = ["lessonDate", "givenDate", "fromDate", "createDate", "date", "homeworkDate", "startDate"]
K_DUE = ["due", "dueDate", "lastFillDate", "toDate", "submitDate", "endDate", "deadline", "dueDateTime"]
K_DUE_LESSON = ["dueLesson", "dueHour", "dueHour", "lessonNumber", "hour", "dueLessonNumber"]
K_ID = ["id", "taskId", "homeworkId", "assignmentId", "itemId", "lessonId"]
K_FILES = ["files", "attachments", "taskFiles", "homeworkFiles", "filesList"]
K_FILE_NAME = ["fileName", "name", "originalName", "title", "displayName"]
K_FILE_TOKEN = ["token", "fileToken", "id", "fileId", "guid"]

HOMEWORK_URL_HINT = re.compile(r"homework|assignment|task|lessons", re.I)


def pick(d: Dict, keys: Iterable[str]) -> Any:
    low = {k.lower(): v for k, v in d.items()}
    for k in keys:
        v = low.get(k.lower())
        if v not in (None, "", [], {}):
            return v
    return None


def iso(v) -> str:
    if not v:
        return ""
    s = str(v)
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return m.group(0)
    m = re.match(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", s)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return ""


def clean(v) -> str:
    if v is None:
        return ""
    s = re.sub(r"<br\s*/?>", "\n", str(v), flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"[ \t]+", " ", s).strip()


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def looks_like_task(d: Dict) -> bool:
    return bool(pick(d, K_SUBJECT)) and bool(pick(d, K_DESC + K_TITLE)) and bool(pick(d, K_GIVEN + K_DUE))


def to_files(d: Dict) -> List[TaskFile]:
    out = []
    raw = pick(d, K_FILES) or []
    if isinstance(raw, dict):
        raw = [raw]
    for f in raw if isinstance(raw, list) else []:
        if not isinstance(f, dict):
            continue
        name, tok = pick(f, K_FILE_NAME), pick(f, K_FILE_TOKEN)
        if name and tok:
            out.append(TaskFile(name=str(name), token=str(tok)))
    return out


def to_task(d: Dict) -> Task:
    subject = clean(pick(d, K_SUBJECT))
    title = clean(pick(d, K_TITLE))
    desc = clean(pick(d, K_DESC))
    given = iso(pick(d, K_GIVEN))
    due = iso(pick(d, K_DUE))
    rid = pick(d, K_ID)
    basis = f"{rid}" if rid else f"{subject}|{given}|{title}|{desc}"
    key = hashlib.sha1(f"{subject}|{basis}".encode()).hexdigest()[:16]
    return Task(key=key, subject=subject, title=title if title != subject else "",
                description=desc, topic=clean(pick(d, K_TOPIC)), teacher=clean(pick(d, K_TEACHER)),
                given=given, due=due, due_lesson=clean(pick(d, K_DUE_LESSON)), files=to_files(d))


def collect_tasks(page, api: Callable, get_file: Callable, discover: bool = False) -> List[Task]:
    captured = []

    def on_resp(r):
        if "webtopserver" not in r.url:
            return
        try:
            captured.append({"url": r.url.split("/server/")[-1], "req": r.request.post_data, "body": r.json()})
        except Exception:
            pass

    page.on("response", on_resp)
    page.goto("https://webtop.smartschool.co.il/dashboard", wait_until="networkidle", timeout=90_000)
    page.wait_for_timeout(3000)
    # open the homework page from the side menu
    for label in ["מטלות ושיעורי בית", "שיעורי בית"]:
        link = page.get_by_text(label, exact=False).first
        if link.count():
            try:
                link.click()
                page.wait_for_load_state("networkidle", timeout=60_000)
                page.wait_for_timeout(4000)
                break
            except Exception as e:
                log.warning("menu click failed: %s", e)
    _debug("captured.json", captured)
    _debug("homework_page.png", page.screenshot(full_page=True))

    tasks: Dict[str, Task] = {}
    for c in captured:
        if not HOMEWORK_URL_HINT.search(c["url"]):
            continue
        for d in walk(c["body"]):
            if looks_like_task(d):
                t = to_task(d)
                if t.key in tasks:
                    tasks[t.key].files = tasks[t.key].files or t.files
                else:
                    tasks[t.key] = t
    log.info("parsed %d task(s) from %d response(s)", len(tasks), len(captured))
    return list(tasks.values())


def tasks_from_probe(results) -> List[Task]:
    """Token mode: build tasks from directly-called API responses (api_probe.json)."""
    tasks: Dict[str, Task] = {}
    for r in results:
        if r.get("status") != 200:
            continue
        for d in walk(r["body"]):
            if looks_like_task(d):
                if "filesCount" not in d:
                    continue  # only assignmentsHomework items (GetByDue), not other lookalikes
                t = to_task(d)
                t.item_id = d.get("id")
                t.files_count = int(d.get("filesCount") or 0)
                tasks.setdefault(t.key, t)
    log.info("parsed %d task(s) from %d probe(s)", len(tasks), len(results))
    return list(tasks.values())
