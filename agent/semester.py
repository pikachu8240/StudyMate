"""Semester planner: one study plan across ALL of a student's courses.

Pure functions (no site imports) so they can be tested and explained in a few lines.

priority(course) = weakness x urgency
  weakness = 1 - average level (0..1)                      (never practised = 0)
  urgency  = 1 + 10 / days_left   when an exam date is set  (an exam in 2 days weighs 6x, in 20 days 1.5x)
             1                    without an exam date
Each day takes `blocks_per_day` blocks. A course that was just picked loses 40 % of its priority for the next pick, so the plan
mixes courses instead of studying one until it is perfect; a course's weakest topics come first. Days after a course's exam are
not used for that course, and the day before an exam is a full review of that course."""
from datetime import date, timedelta

DECAY = 0.6


def _urgency(exam, today):
    if not exam:
        return 1.0
    left = (exam - today).days
    if left < 0:
        return 0.0
    return 1.0 + 10.0 / max(left, 1)


def priority(course, today):
    """course: {"level": 0..1, "exam": date|None}. 0 when the exam has passed."""
    return max(0.0, 1.0 - float(course.get("level") or 0.0)) * _urgency(course.get("exam"), today)


def allocate(courses, today=None, days=7, blocks_per_day=2):
    """courses: [{"code", "title", "level", "exam": date|None, "topics": [{"topic", "name", "pct"}] weakest first}].
    Returns {"days": [{"date", "blocks": [{"course", "topic", "name", "pct", "review"}]}], "share": {code: blocks}}."""
    today = today or date.today()
    live = [c for c in courses if c.get("topics") and priority(c, today) > 0]
    weight = {c["code"]: priority(c, today) for c in live}
    used = {c["code"]: 0 for c in live}
    plan, share = [], {c["code"]: 0 for c in live}
    for i in range(max(1, min(int(days), 21))):
        day = today + timedelta(days=i)
        pool = [c for c in live if not c.get("exam") or day <= c["exam"]]
        blocks, taken = [], set()
        for _ in range(blocks_per_day):
            cand = [c for c in pool if c["code"] not in taken]
            if not cand:
                break
            c = max(cand, key=lambda x: (weight[x["code"]], -used[x["code"]]))
            taken.add(c["code"])
            review = bool(c.get("exam")) and (c["exam"] - day).days == 1       # the day before the exam: full review
            t = c["topics"][used[c["code"]] % len(c["topics"])]
            blocks.append({"course": c["code"], "topic": t["topic"], "name": t["name"], "pct": t.get("pct", 0), "review": review})
            used[c["code"]] += 1
            share[c["code"]] += 1
            weight[c["code"]] *= DECAY
        if blocks:
            plan.append({"date": day.isoformat(), "blocks": blocks})
    return {"days": plan, "share": share}
