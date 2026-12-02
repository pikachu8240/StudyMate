"""A student's goal for one course: reach a level (%) by a date. Rafiq's daily loop (agent/autopilot.py) checks it, tells the
student whether he is on track and adjusts the nudge. One small JSON file; nothing here sends anything.

data/goals.json  ->  {student_code: {course: {"target": 80, "day": "2027-01-20", "created": "2026-12-02", "base": 31}}}"""
import json
import threading
from datetime import date

import config

_LOCK = threading.Lock()


def _file():
    return config.BASE_DIR / "data" / "goals.json"


def _load():
    try:
        return json.loads(_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(d):
    with _LOCK:
        _file().parent.mkdir(parents=True, exist_ok=True)
        tmp = _file().with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        tmp.replace(_file())


def get(student, course):
    g = (_load().get(student) or {}).get(course)
    return dict(g) if g else None


def all_for(student):
    return {c: dict(g) for c, g in (_load().get(student) or {}).items()}


def set_(student, course, target, day, base=None, today=None):
    """Save (or replace) the goal. target is 10..100, day is an ISO date in the future. Returns the goal or None when invalid."""
    today = today or date.today()
    try:
        target = int(target)
        d = date.fromisoformat(str(day)[:10])
    except (TypeError, ValueError):
        return None
    if not (10 <= target <= 100) or d <= today:
        return None
    data = _load()
    g = {"target": target, "day": d.isoformat(), "created": today.isoformat(), "base": base}
    data.setdefault(student, {})[course] = g
    _save(data)
    return g


def clear(student, course):
    data = _load()
    if (data.get(student) or {}).pop(course, None) is not None:
        if not data[student]:
            data.pop(student)
        _save(data)
        return True
    return False


def forget_student(student):
    data = _load()
    if data.pop(student, None) is not None:
        _save(data)


def progress(goal, level, today=None):
    """level: current mean mastery in percent, or None when the student has not practised yet.
    Returns {status: reached|on_track|behind|late|no_data, days_left, gap, per_week}.
    on_track = the straight line from the starting level to the target (by the goal's date) is met today."""
    today = today or date.today()
    day = date.fromisoformat(goal["day"])
    days_left = (day - today).days
    target = goal["target"]
    if level is None:
        return {"status": "no_data", "days_left": days_left, "gap": target, "per_week": None, "expected": None}
    gap = target - level
    if gap <= 0:
        return {"status": "reached", "days_left": days_left, "gap": 0, "per_week": 0, "expected": target}
    if days_left <= 0:
        return {"status": "late", "days_left": days_left, "gap": gap, "per_week": None, "expected": target}
    start = goal.get("base") if goal.get("base") is not None else 0
    created = date.fromisoformat(goal.get("created") or today.isoformat())
    span = max((day - created).days, 1)
    expected = start + (target - start) * min(max((today - created).days / span, 0), 1)
    per_week = round(gap / max(days_left / 7, 1), 1)
    return {"status": "on_track" if level + 3 >= expected else "behind", "days_left": days_left, "gap": gap,
            "per_week": per_week, "expected": round(expected)}
