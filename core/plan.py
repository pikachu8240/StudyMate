"""Study plan (from a student's weak topics) and the weekly report for a doctor (from logs.xlsx). No AI service needed."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

import config


def _day(t):
    try:
        return datetime.strptime(str(t)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def study_plan(mastery, topics, exam_day=None, today=None, per_day=2, max_days=14, exam_max_days=90):
    """mastery: {topic: level 0..1}; topics: [(topic, name)] in course order.
    Without an exam: weakest topics first (never practised = 30 %), `per_day` a day for the next `max_days` days.
    With an exam date: ALL topics still below 80 % are spread over the days left (several a day when time is short,
    one every few days when there is time), and the day before the exam is a full review.
    Returns {"days": [{"date", "topics": [...], "review"}], "exam", "left", "days_left"}."""
    today = today or date.today()
    ranked = sorted(topics, key=lambda t: mastery.get(t[0], 0.3))
    ranked = [t for t in ranked if mastery.get(t[0], 0.0) < 0.8]              # a topic above 80 % needs no plan
    row = lambda t, n: {"topic": t, "name": n, "pct": round(mastery.get(t, 0.0) * 100)}
    if not exam_day or (exam_day - today).days < 1:
        days = []
        for i in range(max_days):
            chunk = ranked[i * per_day:(i + 1) * per_day]
            if not chunk:
                break
            days.append({"date": (today + timedelta(days=i)).isoformat(), "topics": [row(t, n) for t, n in chunk], "review": False})
        return {"days": days, "exam": exam_day.isoformat() if exam_day else "", "left": len(ranked[max_days * per_day:]),
                "days_left": (exam_day - today).days if exam_day else None}
    total = (exam_day - today).days                                           # days before the exam day
    span = min(total, exam_max_days)
    study = max(1, span - 1) if span > 1 else 1                               # keep the last day for a full review
    by_day = {}
    n = len(ranked)
    for i, (t, name) in enumerate(ranked):
        d = (i * study) // n if n > study else round(i * study / max(n, 1))  # evenly over the study days
        by_day.setdefault(min(d, study - 1), []).append(row(t, name))
    days = [{"date": (today + timedelta(days=d)).isoformat(), "topics": by_day[d], "review": False} for d in sorted(by_day)]
    if span > 1:
        days.append({"date": (today + timedelta(days=span - 1)).isoformat(), "review": True,
                     "topics": [row(t, n) for t, n in ranked] or [row(t, n) for t, n in topics]})
    return {"days": days, "exam": exam_day.isoformat(), "left": 0, "days_left": total}


def weekly(questions, answers, visits, names, days=7, today=None):
    """Numbers for the last `days` days of ONE course (rows already filtered by course)."""
    today = today or date.today()
    start = today - timedelta(days=days - 1)
    inr = lambda r: (d := _day(r.get("time"))) is not None and start <= d <= today
    qs, an, vi = [r for r in questions if inr(r)], [r for r in answers if inr(r)], [r for r in visits if inr(r)]
    score = defaultdict(list)
    for a in an:
        if a.get("topic") in names:
            score[a["topic"]].append(1 if str(a.get("correct")) in ("1", "True") else 0)
    weak = sorted(((t, round(100 * sum(v) / len(v)), len(v)) for t, v in score.items() if len(v) >= 3), key=lambda x: x[1])[:3]
    missing = Counter(" ".join(str(q["question"]).lower().split()) for q in qs if q.get("found") == "no" and str(q.get("question", "")).strip())
    helpful = [q["helpful"] for q in qs if q.get("helpful") in ("yes", "no")]
    return {
        "from": start.isoformat(), "to": today.isoformat(),
        "questions": len(qs), "not_found": sum(q.get("found") == "no" for q in qs), "answers": len(an),
        "students": len({r.get("student_code") for r in qs + an + vi if r.get("student_code")}),
        "helpful_pct": round(100 * helpful.count("yes") / len(helpful)) if helpful else None,
        "weak": [{"name": names[t], "avg": a, "n": n} for t, a, n in weak],
        "missing": [{"question": q, "n": n} for q, n in missing.most_common(5)],
    }
