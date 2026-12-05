"""Reminders Rafiq sets for a student ("remind me about the exam on 21/12", "فكرني اذاكر بكرة").  data/reminders.json:
[{"id", "user", "date", "time", "title", "course", "email", "sent"}].  The daily loop (first page of the day, or scripts/rafiq_daily.py)
sends a notification - and an e-mail when mail is set up - on the day (and the day before for an exam)."""
import json
import secrets
import threading
from datetime import date, datetime, timedelta

import config

_LOCK = threading.Lock()
FILE = lambda: config.BASE_DIR / "data" / "reminders.json"


def _load():
    try:
        return json.loads(FILE().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _save(rows):
    FILE().parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE().with_suffix(".tmp")
    tmp.write_text(json.dumps(rows[-5000:], ensure_ascii=False), encoding="utf-8")
    tmp.replace(FILE())


def add(user, day, title, time="", course="", email="", exam=False):
    with _LOCK:
        rows = _load()
        dup = next((r for r in rows if r["user"] == user and r["date"] == day and r["title"] == title), None)
        if dup:
            return dup
        r = {"id": secrets.token_hex(4), "user": user, "date": day, "time": time, "title": title[:140], "course": course, "email": email,
             "exam": bool(exam), "sent": [], "made": datetime.now().strftime("%Y-%m-%d %H:%M")}
        rows.append(r)
        _save(rows)
        return r


def for_user(user):
    return [r for r in _load() if r["user"] == user]


def due(today=None):
    """-> [(reminder, "today" | "tomorrow")] not sent yet: every reminder on its day, and exams also the day before."""
    today = today or date.today()
    out = []
    for r in _load():
        try:
            d = date.fromisoformat(r["date"])
        except ValueError:
            continue
        if d == today and "today" not in r["sent"]:
            out.append((r, "today"))
        elif r.get("exam") and d == today + timedelta(days=1) and "tomorrow" not in r["sent"]:
            out.append((r, "tomorrow"))
    return out


def mark(rid, when):
    with _LOCK:
        rows = _load()
        for r in rows:
            if r["id"] == rid and when not in r["sent"]:
                r["sent"].append(when)
        _save(rows)


def send_due(push, mail=None, email_of=None, today=None):
    """Send what is due: push(to, kind, title, body, link); mail(to, subject, text) when given. -> number sent."""
    n = 0
    for r, when in due(today):
        title = ("Reminder: " if when == "today" else "Tomorrow: ") + r["title"]
        body = r["title"] + (f" · {r['time']}" if r.get("time") else "") + f" · {r['date']}"
        if r.get("exam") and when == "today":                          # the morning of the exam: a short good-luck note from Rafiq
            title = "Good luck today! / بالتوفيق النهارده! 🍀"
            body = body + "\nRafiq: take a breath, read each question twice, and start with the ones you know. / رفيق: خد نفس، اقرا كل سؤال مرتين، وابدأ بالأسئلة اللي عارفها."
        push([r["user"]], "reminder", title, body, "/calendar")
        to = r.get("email") or (email_of(r["user"]) if email_of else "")
        if mail and to:
            try:
                mail(to, "Masar · " + title, "Rafiq reminder\n\n" + body + "\n\nتذكير من رفيق: " + body)
            except Exception:                                          # noqa: BLE001 - a mail problem never stops the loop
                pass
        mark(r["id"], when)
        n += 1
    return n
