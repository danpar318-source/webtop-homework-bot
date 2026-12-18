"""Webtop (SmartSchool) access: Ministry of Education login with Playwright,
then the app's own JSON API (cookie auth) from inside the logged-in page."""
import json
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from playwright.sync_api import sync_playwright, Page

log = logging.getLogger(__name__)

WEBTOP = "https://webtop.smartschool.co.il"
API = "https://webtopserver.smartschool.co.il/server"
MOE_ENTRY = "https://www.webtop.co.il/applications/loginMOENew/default.aspx"
DEBUG_DIR = Path(os.environ.get("DEBUG_DIR", "debug"))
UA = ("Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


@dataclass
class TaskFile:
    name: str
    token: str
    _page: Optional[Page] = field(default=None, repr=False)
    _data: Optional[bytes] = field(default=None, repr=False)

    def download(self) -> bytes:
        return self._data or b""


@dataclass
class Task:
    key: str
    subject: str
    title: str = ""
    description: str = ""
    topic: str = ""
    teacher: str = ""
    given: str = ""        # ISO date the task was given in class
    due: str = ""          # ISO due date
    due_lesson: str = ""
    files: List[TaskFile] = field(default_factory=list)


def _debug(name: str, data) -> None:
    DEBUG_DIR.mkdir(exist_ok=True)
    p = DEBUG_DIR / name
    if isinstance(data, (bytes, bytearray)):
        p.write_bytes(data)
    elif isinstance(data, str):
        p.write_text(data, encoding="utf-8")
    else:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _dump(page: Page, tag: str) -> str:
    info = f"url={page.url} title={page.title()!r}"
    try:
        _debug(f"{tag}.png", page.screenshot(full_page=True))
        _debug(f"{tag}.html", page.content())
        body = page.locator("body").inner_text()[:600]
        info += " text(reversed)=" + " / ".join(l[::-1] for l in body.splitlines() if l.strip())
        # Android terminals draw Hebrew visually reversed; print a copy that reads correctly there
        log.error("page text (reversed for terminal):\n%s", "\n".join(l[::-1] for l in body.splitlines() if l.strip()))
    except Exception as e:
        info += f" (dump failed: {e})"
    log.error("%s: %s", tag, info)
    return info


def _enter_moe(page: Page) -> None:
    """Reach lgn.edu.gov.il, trying the direct entry first, then the Webtop button."""
    try:
        page.goto(MOE_ENTRY, wait_until="domcontentloaded", timeout=45_000)
        page.wait_for_url(re.compile(r"lgn\.edu\.gov\.il"), timeout=30_000)
        return
    except Exception as e:
        log.warning("direct MoE entry failed (%s)", str(e).splitlines()[0])
        _dump(page, "moe_entry_fail")
    page.goto(WEBTOP + "/account/login", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(5000)
    try:
        page.get_by_role("button", name=re.compile("אשר cookies")).click(timeout=3000)
    except Exception:
        pass
    page.get_by_role("button", name=re.compile("הזדהות משרד החינוך")).click(timeout=20_000)
    page.wait_for_url(re.compile(r"lgn\.edu\.gov\.il"), timeout=60_000)


def login(page: Page) -> None:
    user = os.environ["MOE_USERNAME"].strip()
    pwd = os.environ["MOE_PASSWORD"].strip()
    log.info("opening Ministry of Education login")
    try:
        _enter_moe(page)
    except Exception as e:
        info = _dump(page, "login_fail")
        raise RuntimeError(f"could not reach MoE login page: {str(e).splitlines()[0]} | {info}")
    page.wait_for_load_state("networkidle", timeout=60_000)
    # make sure the "username + password" tab is selected
    tab = page.get_by_role("tab", name=re.compile("קוד משתמש וסיסמה"))
    if tab.count() and not page.get_by_role("textbox", name="קוד המשתמש שלך").is_visible():
        tab.first.click()
    box = page.get_by_role("textbox", name="קוד המשתמש שלך")
    box.click()
    box.press_sequentially(user, delay=70)          # real key events, the page validates on them
    pw = page.locator('input[type="password"]:visible').first
    pw.click()
    pw.press_sequentially(pwd, delay=70)
    page.wait_for_timeout(2500)
    log.info("submitting (url=%s) user_len=%s pass_len=%s", page.url,
             len(box.input_value()), len(pw.input_value()))
    btn = page.locator('button[type="submit"]:visible, input[type="submit"]:visible').first
    if btn.count():
        bb = btn.bounding_box()
        if bb:  # move the mouse like a person before clicking
            page.mouse.move(bb["x"] + bb["width"] / 2 - 60, bb["y"] + bb["height"] / 2 + 30, steps=12)
            page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2, steps=15)
        page.wait_for_timeout(700)
        log.info("clicking submit button (once)")
        btn.click()
    else:
        log.info("no submit button found, pressing Enter")
        pw.press("Enter")
    page.wait_for_timeout(8000)
    try:
        page.wait_for_url(re.compile(r"webtop\.smartschool\.co\.il/(?!account/login)"), timeout=90_000)
    except Exception:
        info = _dump(page, "login_fail")
        raise RuntimeError(f"login did not reach Webtop | {info}")
    page.wait_for_load_state("networkidle", timeout=60_000)
    log.info("logged in: %s", page.url)


def api(page: Page, path: str, body: dict) -> dict:
    """POST to the Webtop API from inside the page (same cookies/CORS as the app)."""
    res = page.evaluate(
        """async ([url, body]) => {
            const r = await fetch(url, {method: 'POST', credentials: 'include',
                headers: {'Content-Type': 'application/json', 'language': 'he', 'rememberMe': '0'},
                body: JSON.stringify(body)});
            return {status: r.status, text: await r.text()};
        }""",
        [f"{API}/{path}", body],
    )
    if res["status"] != 200:
        raise RuntimeError(f"{path}: HTTP {res['status']} {res['text'][:200]}")
    return json.loads(res["text"])


KNOWN: set = set()  # task keys already sent (set by main) - files are only downloaded for new tasks


def get_url(page: Page, url: str) -> bytes:
    """Download a file via its full (pre-signed) URL from inside the logged-in page."""
    import base64
    res = page.evaluate(
        """async (url) => {
            const r = await fetch(url, {credentials: 'include'});
            if (!r.ok) return {status: r.status, b64: ''};
            const buf = new Uint8Array(await r.arrayBuffer());
            let s = ''; for (let i = 0; i < buf.length; i += 0x8000)
                s += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
            return {status: r.status, b64: btoa(s)};
        }""",
        url,
    )
    if res["status"] != 200:
        raise RuntimeError(f"file download HTTP {res['status']}")
    return base64.b64decode(res["b64"])


def attach_files(page: Page, child: str, tasks: List[Task]) -> None:
    for t in tasks:
        n = getattr(t, "files_count", 0)
        if not n or t.key in KNOWN:
            continue
        r = _raw_post(page, "api/assignmentsHomework/GetAssignment",
                      {"id": child, "year": 0, "historyId": t.item_id})
        try:
            files = json.loads(r["text"])["data"].get("files") or []
        except Exception as e:  # noqa: BLE001
            log.warning("GetAssignment failed for %s: %s", t.key, e)
            continue
        for f in files:
            name = f.get("displayName") or f.get("fileName") or "file"
            if "." not in name:
                name += f.get("fileExtantion", "")
            tf = TaskFile(name=name, token=f.get("fileUrl", ""))
            try:
                tf._data = get_url(page, tf.token)
                t.files.append(tf)
                log.info("downloaded %s (%d bytes)", name, len(tf._data))
            except Exception as e:  # noqa: BLE001
                log.warning("file %s failed: %s", name, e)


def get_file(page: Page, token: str) -> bytes:
    b64 = page.evaluate(
        """async (url) => {
            const r = await fetch(url, {credentials: 'include'});
            const buf = new Uint8Array(await r.arrayBuffer());
            let s = ''; for (let i = 0; i < buf.length; i += 0x8000)
                s += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
            return btoa(s);
        }""",
        f"{API}/api/stream/GetFile?token={token}",
    )
    import base64
    return base64.b64decode(b64)


PROBES = [
    ("api/dashboard/CheckToken", {}),
    ("api/dashboard/InitDashboard", {}),
    ("api/dashboard/GetHomeWork", {}),
    ("api/PupilCard/GetPupilLessonsAndHomework", {}),
    ("api/assignmentsHomework/GetBySubject", {}),
    ("api/Spaces/GetMyTasksList", {}),
]


def _raw_post(page: Page, path: str, body: dict) -> dict:
    return page.evaluate(
        """async ([url, body]) => {
            try {
                const r = await fetch(url, {method: 'POST', credentials: 'include',
                    headers: {'Content-Type': 'application/json', 'language': 'he', 'rememberMe': '0'},
                    body: JSON.stringify(body)});
                return {status: r.status, text: await r.text()};
            } catch (e) { return {status: -1, text: String(e)}; }
        }""",
        [f"{API}/{path}", body],
    )


def token_login(ctx, page: Page, token: str) -> None:
    """Use a long-lived webToken cookie (captured once from a real browser) instead of a password.

    The Angular app is NOT loaded (it redirects to /account/login on its own checks); we stay on the
    static login page, which is on the right origin, and call the API directly with the cookie.
    """
    for dom in (".smartschool.co.il", "webtopserver.smartschool.co.il", "webtop.smartschool.co.il"):
        try:
            ctx.add_cookies([{"name": "webToken", "value": token, "domain": dom, "path": "/",
                              "secure": True, "sameSite": "None"}])
        except Exception as e:  # noqa: BLE001
            log.warning("cookie for %s: %s", dom, e)
    page.goto(WEBTOP + "/account/login", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(2000)
    results = []
    for path, body in PROBES:
        r = _raw_post(page, path, body)
        txt = r["text"]
        log.info("probe %s -> %s (%d chars)", path, r["status"], len(txt))
        try:
            parsed = json.loads(txt)
        except Exception:  # noqa: BLE001
            parsed = txt[:500]
        results.append({"path": path, "req": body, "status": r["status"], "body": parsed})
    # second round: the real homework endpoints (shapes taken from Webtop's own JS)
    child = None
    try:
        init = next(x for x in results if x["path"].endswith("InitDashboard"))["body"]
        child = init["data"]["childrens"][0]["id"]
    except Exception as e:  # noqa: BLE001
        log.warning("no child id in InitDashboard: %s", e)
    if child:
        for path, body in [("api/assignmentsHomework/GetAccess", {"id": child, "year": 0}),
                           ("api/assignmentsHomework/GetByDue", {"id": child, "year": 0})]:
            r = _raw_post(page, path, body)
            txt = r["text"]
            log.info("probe %s -> %s (%d chars)", path, r["status"], len(txt))
            try:
                parsed = json.loads(txt)
            except Exception:  # noqa: BLE001
                parsed = txt[:500]
            results.append({"path": path, "req": {"id": "<child>", "year": 0}, "status": r["status"], "body": parsed})
    # third round: details (files) for a few assignments that have attachments
    try:
        by_due = next(x for x in results if x["path"].endswith("GetByDue"))["body"]
        with_files = [i for i in by_due["data"]["items"] if i.get("filesCount")][:2]
    except Exception:  # noqa: BLE001
        with_files = []
    for it in with_files:
        body = {"id": child, "year": 0, "historyId": it["id"]}
        r = _raw_post(page, "api/assignmentsHomework/GetAssignment", body)
        txt = r["text"]
        log.info("probe GetAssignment(%s) -> %s (%d chars)", it["id"], r["status"], len(txt))
        try:
            parsed = json.loads(txt)
        except Exception:  # noqa: BLE001
            parsed = txt[:500]
        results.append({"path": "api/assignmentsHomework/GetAssignment", "req": {"historyId": it["id"]},
                        "status": r["status"], "body": parsed})
    _debug("api_probe.json", results)
    ok = [x for x in results if x["status"] == 200]
    if not ok:
        raise RuntimeError("WEBTOP_TOKEN: no API call succeeded (statuses=%s)" % [x["status"] for x in results])
    ctx.webtop_probe = results  # type: ignore[attr-defined]
    ctx.webtop_child = child  # type: ignore[attr-defined]
    log.info("token login ok (%d/%d probes returned 200)", len(ok), len(results))


def _persist_rotated_token(ctx, old: str) -> None:
    """If Webtop answered with a refreshed webToken cookie, keep it (sliding expiry => no manual refresh)."""
    try:
        vals = {c["value"] for c in ctx.cookies() if c["name"] == "webToken" and len(c["value"]) > 100}
        new = next((v for v in vals if v != old), "")
        if not new:
            log.info("webToken unchanged by the server")
            return
        path = os.path.expanduser(os.environ.get("HOMEWORK_ENV_FILE", "~/.homework-bot.env"))
        lines = [l for l in open(path, encoding="utf-8").read().splitlines()
                 if not l.lstrip("# ").startswith("WEBTOP_TOKEN=")] if os.path.exists(path) else []
        lines.append("WEBTOP_TOKEN=" + new)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        os.chmod(path, 0o600)
        log.info("webToken was refreshed by the server and saved (%d chars)", len(new))
    except Exception as e:  # noqa: BLE001
        log.warning("could not persist rotated token: %s", e)


def mint_token_via_bio(ctx, page: Page, path: str) -> str:
    """Mint a fresh webToken from a loginByBio request body captured once from a real browser."""
    body = json.load(open(path, encoding="utf-8"))
    page.goto(WEBTOP + "/account/login", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(2000)
    r = _raw_post(page, "api/user/loginByBio", body)
    log.info("loginByBio -> %s (%d chars)", r["status"], len(r["text"]))
    if r["status"] != 200:
        raise RuntimeError(f"loginByBio HTTP {r['status']}")
    for c in ctx.cookies():
        if c["name"] == "webToken" and c["value"]:
            log.info("loginByBio: webToken from Set-Cookie")
            return c["value"]
    try:
        data = json.loads(r["text"])
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"loginByBio: bad JSON: {e}") from e

    def find(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and "token" in k.lower() and len(v) > 40:
                    return v
                f = find(v)
                if f:
                    return f
        elif isinstance(o, list):
            for v in o:
                f = find(v)
                if f:
                    return f
        return None

    tok = find(data)
    if tok:
        log.info("loginByBio: token from response body")
        return tok
    keys = list(data.keys()) if isinstance(data, dict) else type(data).__name__
    inner = list(data["data"].keys()) if isinstance(data, dict) and isinstance(data.get("data"), dict) else None
    raise RuntimeError(f"loginByBio: no token found (keys={keys}, data keys={inner}, status={data.get('status') if isinstance(data, dict) else None})")


def fetch_tasks(discover: bool = False) -> List[Task]:
    from .parse import collect_tasks  # endpoint + field mapping
    with sync_playwright() as p:
        # "chromium" channel = the full browser in the new headless mode (harder to tell from a real Chrome)
        browser = p.chromium.launch(channel="chromium", headless=True,
                                    args=["--disable-blink-features=AutomationControlled"])
        ctx = browser.new_context(locale="he-IL", timezone_id="Asia/Jerusalem", user_agent=UA,
                                  viewport={"width": 1366, "height": 900})
        ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        page = ctx.new_page()
        try:
            token = os.environ.get("WEBTOP_TOKEN", "").strip()
            if os.environ.get("TOKEN_FROM_WHATSAPP", "").strip() == "1":
                try:  # a token the owner sent to his own WhatsApp chat ("WT:<token>") wins
                    from .whatsapp import GreenApi
                    wa_token = GreenApi().latest_self_token()
                    if wa_token:
                        token = wa_token
                        log.info("using the token from the WhatsApp self-chat (%d chars)", len(wa_token))
                except Exception as e:  # noqa: BLE001
                    log.warning("could not read token from WhatsApp: %s", e)
            bio = os.environ.get("WEBTOP_BIO_FILE", "").strip()
            if bio and os.path.exists(os.path.expanduser(bio)):
                token = mint_token_via_bio(ctx, page, os.path.expanduser(bio))
            if token:
                token_login(ctx, page, token)
                _persist_rotated_token(ctx, token)
                from .parse import tasks_from_probe
                tasks = tasks_from_probe(ctx.webtop_probe)
                attach_files(page, ctx.webtop_child, tasks)
                return tasks
            else:
                if os.environ.get("ALLOW_PASSWORD_LOGIN", "").strip() != "1":
                    raise RuntimeError("no Webtop token: send yourself a WhatsApp message  WT:<webToken>  "
                                       "(password login is disabled to avoid locking the account)")
                login(page)
            tasks = collect_tasks(page, api, get_file, discover=discover)
            # download attachments while the session is alive
            for t in tasks:
                for f in t.files:
                    if f._data is None:
                        f._data = get_file(page, f.token)
            return tasks
        finally:
            browser.close()
