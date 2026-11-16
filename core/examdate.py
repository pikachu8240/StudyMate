"""The exam date a student sets for himself, per course (the exam countdown). data/exam_dates.json = {student: {course: "YYYY-MM-DD"}}."""
import json
import threading
from datetime import date

import config

_LOCK = threading.Lock()


def _file():
    return config.BASE_DIR / "data" / "exam_dates.json"


def _load():
    try:
        return json.loads(_file().read_text(encoding="utf-8"))
    except Exception:                                            # noqa: BLE001
        return {}


def get(student, course):
    """The student's own exam date for the course (a date) or None."""
    v = _load().get(student, {}).get(course)
    try:
        return date.fromisoformat(v) if v else None
    except ValueError:
        return None


def set_(student, course, day):
    """Save (day = date) or remove (day = None) the student's exam date for the course."""
    with _LOCK:
        d = _load()
        mine = d.setdefault(student, {})
        if day:
            mine[course] = day.isoformat()
        else:
            mine.pop(course, None)
        if not mine:
            d.pop(student, None)
        _file().parent.mkdir(parents=True, exist_ok=True)
        _file().write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def forget_student(student):
    with _LOCK:
        d = _load()
        if d.pop(student, None) is not None:
            _file().write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def countdown(day, today=None):
    """{"days", "weeks", "rest", "date", "past", "today"} for the card."""
    if not day:
        return None
    today = today or date.today()
    n = (day - today).days
    return {"days": max(0, n), "weeks": max(0, n) // 7, "rest": max(0, n) % 7, "date": day.isoformat(), "past": n < 0, "today": n == 0}
