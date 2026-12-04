"""A student's own calendar events (study sessions Rafiq adds to his plan). data/events.json:
{user_key: [{"id", "date", "time", "title", "note", "course", "by"}]}. Shown on the calendar next to the doctors' exams."""
import json
import secrets
import threading

import config

_LOCK = threading.Lock()
MAX_PER_USER = 200


def FILE():
    return config.BASE_DIR / "data" / "events.json"


def _load():
    try:
        return json.loads(FILE().read_text(encoding="utf-8"))
    except Exception:                                    # noqa: BLE001
        return {}


def _save(d):
    FILE().parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE().with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    tmp.replace(FILE())


def add(user, date, title, time="", note="", course="", by="rafiq"):
    with _LOCK:
        d = _load()
        rows = d.get(user, [])
        dup = next((r for r in rows if r["date"] == date and r["title"] == title), None)
        if dup:
            return dup
        ev = {"id": secrets.token_hex(4), "date": date, "time": time or "", "title": title[:120], "note": note[:300],
              "course": course, "by": by}
        d[user] = (rows + [ev])[-MAX_PER_USER:]
        _save(d)
        return ev


def for_user(user):
    return sorted(_load().get(user, []), key=lambda r: (r["date"], r["time"]))


def remove(user, ev_id):
    with _LOCK:
        d = _load()
        before = len(d.get(user, []))
        d[user] = [r for r in d.get(user, []) if r["id"] != ev_id]
        _save(d)
        return len(d[user]) < before


def forget(user):
    with _LOCK:
        d = _load()
        if d.pop(user, None) is not None:
            _save(d)


def set_time(user, ev_id, time):
    """Set the time (HH:MM) of one event; -> the event or None."""
    with _LOCK:
        d = _load()
        for r in d.get(user, []):
            if r["id"] == ev_id:
                r["time"] = time
                _save(d)
                return r
    return None
