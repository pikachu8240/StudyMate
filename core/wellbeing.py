"""Student wellbeing space: a private chat with Rafiq about how the student feels, and booking a one-to-one session with the counsellor.

  chat          every student message + Rafiq's answer, kept per student (data/wellbeing_chats.json); each student message gets a category
                (emotional / academic / health / crisis / other) so the care admin sees what kind of problem it is.
  appointments  data/wellbeing_appointments.json: Sunday-Thursday, 09:00-14:00, one-hour sessions (hours / days editable by the care admin).
                A slot can be taken by one student only; a student holds at most 2 upcoming sessions and 1 per day.
  stats         numbers for the care admin's dashboard (who wrote, what about, today's sessions, open requests).
Nothing here diagnoses anyone: it only keeps what the student wrote and what they asked for, for the person responsible for care."""
import json
import re
import secrets
import threading
from datetime import date, datetime, timedelta

import config

_lock = threading.Lock()
CHATS = lambda: config.BASE_DIR / "data" / "wellbeing_chats.json"
APPTS = lambda: config.BASE_DIR / "data" / "wellbeing_appointments.json"
SETTINGS = lambda: config.BASE_DIR / "data" / "wellbeing_settings.json"
KEEP_CHAT = 300
MAX_UPCOMING = 2
DEFAULTS = {"days": [6, 0, 1, 2, 3], "start": 9, "end": 14, "minutes": 60, "horizon": 14}      # python weekday: Mon=0 ... Sun=6  ->  Sun..Thu
DAY_NAMES = {"en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "ar": ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]}
STATUS = ("booked", "done", "cancelled", "missed")
CATEGORIES = ("crisis", "emotional", "academic", "health", "other")
CLASS_TO_CAT = {"crisis": "crisis", "distress": "emotional", "negative": "emotional", "exam_stress": "academic", "unmotivated": "academic", "sick_tired": "health"}


def _load(f, default):
    try:
        return json.loads(f().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(f, data):
    p = f()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _now():
    return datetime.now()


# ------------------------------------------------------------------ settings (the care admin edits the working hours)
def settings():
    s = dict(DEFAULTS)
    raw = _load(SETTINGS, {})
    for k in ("start", "end", "minutes", "horizon"):
        try:
            s[k] = int(raw[k])
        except (KeyError, TypeError, ValueError):
            pass
    if isinstance(raw.get("days"), list):
        s["days"] = [d for d in raw["days"] if isinstance(d, int) and 0 <= d <= 6]
    s["start"] = max(0, min(s["start"], 22))
    s["end"] = max(s["start"] + 1, min(s["end"], 23))
    s["minutes"] = max(30, min(s["minutes"], 180))
    s["horizon"] = max(1, min(s["horizon"], 60))
    return s


def set_settings(form):
    """form: start, end, minutes, horizon and 'day' (list of python weekday numbers)."""
    cur = settings()
    try:
        days = sorted({int(x) for x in form.getlist("day") if str(x).isdigit() and 0 <= int(x) <= 6})
    except AttributeError:
        days = cur["days"]
    new = {"days": days or cur["days"]}
    for k in ("start", "end", "minutes", "horizon"):
        try:
            new[k] = int(form.get(k, cur[k]))
        except (TypeError, ValueError):
            new[k] = cur[k]
    with _lock:
        _save(SETTINGS, new)
    return settings()


# ------------------------------------------------------------------ the private chat
def category_of(intent):
    return CLASS_TO_CAT.get(str(intent), "other")


def chat(student):
    return _load(CHATS, {}).get(student, [])


def add_chat(student, who, text, cat="", level="", course=""):
    with _lock:
        data = _load(CHATS, {})
        rows = data.setdefault(student, [])
        rows.append({"t": _now().strftime("%Y-%m-%d %H:%M"), "who": who, "text": str(text)[:1500], "cat": cat, "level": level, "course": course})
        data[student] = rows[-KEEP_CHAT:]
        _save(CHATS, data)


def clear_chat(student):
    with _lock:
        data = _load(CHATS, {})
        data.pop(student, None)
        _save(CHATS, data)


def recent_summary(student, limit=6):
    """What the student told Rafiq lately (their own words), used as the 'what is it about?' note of a booking."""
    mine = [r["text"] for r in chat(student) if r["who"] == "me"][-limit:]
    return " | ".join(mine)[:600]


def last_category(student):
    """The most serious category among the student's recent messages."""
    rows = [r for r in chat(student) if r["who"] == "me"][-12:]
    for c in CATEGORIES:
        if any(r.get("cat") == c for r in rows):
            return c
    return "other"


def last_course(student):
    for r in reversed([r for r in chat(student) if r["who"] == "me"]):
        if r.get("course"):
            return r["course"]
    return ""


# ------------------------------------------------------------------ appointments
def _all():
    return _load(APPTS, [])


def _parse(d, t):
    try:
        return datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M")
    except ValueError:
        return None


def day_times(d, st=None):
    """['09:00', '10:00', ...] a session can start at on date d (empty on a day off)."""
    st = st or settings()
    if d.weekday() not in st["days"]:
        return []
    out, cur, end = [], datetime.combine(d, datetime.min.time()).replace(hour=st["start"]), datetime.combine(d, datetime.min.time()).replace(hour=st["end"])
    while cur + timedelta(minutes=st["minutes"]) <= end:
        out.append(cur.strftime("%H:%M"))
        cur += timedelta(minutes=st["minutes"])
    return out


def slots(lang="en", start=None):
    """The booking calendar: [{date, label, times: [{time, free, mine?}]}] for the next `horizon` days (days off are left out)."""
    st = settings()
    today = start or date.today()
    taken = {(a["date"], a["time"]) for a in _all() if a["status"] == "booked"}
    now = _now()
    out = []
    for i in range(st["horizon"] + 1):
        d = today + timedelta(days=i)
        times = []
        for t in day_times(d, st):
            when = _parse(d.isoformat(), t)
            times.append({"time": t, "free": (d.isoformat(), t) not in taken and when > now + timedelta(minutes=30)})
        if times:
            out.append({"date": d.isoformat(), "label": f"{DAY_NAMES[lang if lang in DAY_NAMES else 'en'][d.weekday()]} {d.day}/{d.month}", "times": times})
    return out


def mine(student, upcoming_only=False):
    now = _now()
    rows = [a for a in _all() if a["student"] == student]
    if upcoming_only:
        rows = [a for a in rows if a["status"] == "booked" and (_parse(a["date"], a["time"]) or now) >= now - timedelta(minutes=60)]
    return sorted(rows, key=lambda a: (a["date"], a["time"]), reverse=upcoming_only is False)


def book(student, name, d, t, note="", category="other", course="", level_pct=None):
    """-> (appointment | None, error key). Errors: bad_slot / taken / limit / same_day."""
    st = settings()
    try:
        dd = datetime.strptime(d, "%Y-%m-%d").date()
    except ValueError:
        return None, "bad_slot"
    when = _parse(d, t)
    if not when or t not in day_times(dd, st) or when <= _now() + timedelta(minutes=30) or dd > date.today() + timedelta(days=st["horizon"]):
        return None, "bad_slot"
    with _lock:
        rows = _all()
        if any(a["status"] == "booked" and a["date"] == d and a["time"] == t for a in rows):
            return None, "taken"
        up = [a for a in rows if a["student"] == student and a["status"] == "booked" and (_parse(a["date"], a["time"]) or when) >= _now()]
        if len(up) >= MAX_UPCOMING:
            return None, "limit"
        if any(a["date"] == d for a in up):
            return None, "same_day"
        a = {"id": secrets.token_hex(4), "student": student, "name": name, "date": d, "time": t, "minutes": st["minutes"], "note": re.sub(r"\s+", " ", str(note or "")).strip()[:600],
             "category": category if category in CATEGORIES else "other", "course": course or "", "level_pct": level_pct, "status": "booked",
             "created": _now().strftime("%Y-%m-%d %H:%M"), "admin_note": ""}
        rows.append(a)
        _save(APPTS, rows)
    return a, ""


def cancel(appt_id, student=None):
    """The student cancels their own booking (or the care admin passes student=None)."""
    with _lock:
        rows = _all()
        for a in rows:
            if a["id"] == appt_id and (student is None or a["student"] == student) and a["status"] == "booked":
                a["status"] = "cancelled"
                _save(APPTS, rows)
                return a
    return None


def set_status(appt_id, status, admin_note=None):
    if status not in STATUS:
        return None
    with _lock:
        rows = _all()
        for a in rows:
            if a["id"] == appt_id:
                a["status"] = status
                if admin_note is not None:
                    a["admin_note"] = str(admin_note)[:600]
                _save(APPTS, rows)
                return a
    return None


def all_appointments():
    return sorted(_all(), key=lambda a: (a["date"], a["time"]))


# ------------------------------------------------------------------ dashboard numbers
def stats(days=30):
    """{writers_7, writers_30, messages_30, by_cat (students per category, last `days`), crisis_students, today [..], upcoming [..], open_requests, done_30}."""
    now = _now()
    cut = {n: (now - timedelta(days=n)).strftime("%Y-%m-%d %H:%M") for n in (7, days)}
    chats = _load(CHATS, {})
    w7, w30, msgs, by_cat, crisis = set(), set(), 0, {c: set() for c in CATEGORIES}, set()
    for s, rows in chats.items():
        for r in rows:
            if r["who"] != "me":
                continue
            if r["t"] >= cut[7]:
                w7.add(s)
            if r["t"] >= cut[days]:
                w30.add(s)
                msgs += 1
                by_cat.setdefault(r.get("cat") or "other", set()).add(s)
                if r.get("cat") == "crisis":
                    crisis.add(s)
    appts = _all()
    td = date.today().isoformat()
    booked = [a for a in appts if a["status"] == "booked"]
    return {"writers_7": len(w7), "writers_30": len(w30), "messages_30": msgs, "by_cat": {c: len(v) for c, v in by_cat.items()}, "crisis_students": len(crisis),
            "today": sorted([a for a in booked if a["date"] == td], key=lambda a: a["time"]),
            "upcoming": sorted([a for a in booked if a["date"] > td], key=lambda a: (a["date"], a["time"]))[:30],
            "past_open": sorted([a for a in booked if a["date"] < td], key=lambda a: (a["date"], a["time"])),
            "done_30": sum(1 for a in appts if a["status"] == "done" and a["date"] >= cut[days][:10]),
            "booked_total": len(booked)}


def student_view(student):
    """Everything the care admin may see about one student who contacted care: their messages (own words), category and sessions."""
    return {"chat": [r for r in chat(student) if r["who"] == "me"][-20:], "appointments": mine(student)}
