"""Early-warning loop: three small agents hand work to each other, and a human approves the last step.

  Monitor  -> finds the students of a course who are falling behind (level / inactive days),
  Planner  -> builds each of them a short recovery plan from THEIR weakest topics and the next exam,
  Writer   -> drafts one kind message per student (template, so it works with no model and cannot invent facts),
  Doctor   -> presses Approve; only then does anything reach a student (app.assistant_approve).

Nothing here sends anything. Each draft is stored as a pending proposal in the doctor's agent memory."""
import datetime as _d
import secrets

from core import mastery as M, plan as planlib, schedule
from core.logger import read_sheet

MAX_STUDENTS = 500          # every falling-behind student of the course gets a draft (drafts are templates, cheap)

_MSG = {
    "en": "Hi {name}, {state} The weakest parts are {weak}. {exam}A short plan for you: {first}. A few focused sessions this week will help a lot.",
    "ar": "أهلاً {name}، {state} أضعف الأجزاء: {weak}. {exam}خطة قصيرة ليك: {first}. كام جلسة مركّزة الأسبوع ده هتفرق معاك كتير.",
}
_STATE = {
    "en": ("your level in {course} is {level}%.", "you have not practised {course} lately."),
    "ar": ("مستواك في {course} {level}%.", "لسه ما ذاكرتش {course} في الفترة الأخيرة."),
}


def _topics(ctx, code):
    t = ctx.state(code)["topics"]
    ar = ctx.lang == "ar"
    return [(r.topic, (r.name_ar if ar and r.name_ar else r["name"])) for _, r in t.iterrows()]


def _next_exam(code, today):
    nxt = next((r for r in schedule.for_courses([code]) if r["when"][:10] >= today.isoformat()), None)
    return _d.date.fromisoformat(nxt["when"][:10]) if nxt else None


def run(ctx, code, today=None, limit=MAX_STUDENTS):
    """Returns {"course", "found", "items": [{"id","student","name","level","weak","plan","message"}]}; drafts are saved as pending."""
    today = today or ctx.today or _d.date.today()
    lang = "ar" if ctx.lang == "ar" else "en"
    pf = getattr(ctx, "prefs", None) or {}
    risk = list(ctx.course_risk(code, low=pf.get("warn_level"), days=pf.get("warn_days")) if pf else ctx.course_risk(code))
    out = {"course": code, "found": len(risk), "items": []}
    if not risk:
        return out
    st = ctx.state(code)
    tmap = st.get("mastery_map") or st["qid_topic"]
    topics = _topics(ctx, code)
    exam = _next_exam(code, today)
    title = ctx.course_title(code, lang)
    answers = [a for a in read_sheet("Answers") if a.get("course") == code]
    waiting = {(p.get("course"), c) for p in ctx.memory.get("pending", {}).values() for c in p.get("students", [])}
    out["already_waiting"] = 0
    for r in risk[:limit]:
        if (code, r["code"]) in waiting:                      # one draft per student: do not stack a second one
            out["already_waiting"] += 1
            continue
        m = M.replay([a for a in answers if a.get("student_code") == r["code"]], tmap)
        weak = [n for t, n in sorted(topics, key=lambda x: m.get(x[0], 0.0))[:3]]
        plan = planlib.study_plan(m, topics, exam if exam and exam > today else None, today=today, max_days=5)
        first = ", ".join(t["name"] for t in (plan["days"][0]["topics"] if plan["days"] else [])[:2]) or ", ".join(weak[:2])
        exam_txt = ""
        if exam and exam >= today:
            n = (exam - today).days
            exam_txt = (f"الامتحان بعد {n} يوم. " if lang == "ar" else f"Your exam is in {n} days. ")
        state = (_STATE[lang][0] if r["level"] is not None else _STATE[lang][1]).format(course=title, level=r["level"])
        msg = _MSG[lang].format(name=str(r["name"]).split(" ")[0], state=state, weak=", ".join(weak), exam=exam_txt, first=first)[:400]
        pid = secrets.token_hex(4)
        ctx.memory.setdefault("pending", {})[pid] = {"course": code, "students": [r["code"]], "message": msg,
                                                     "made": _d.datetime.now().strftime("%Y-%m-%d %H:%M"), "source": "early_warning"}
        ctx.proposals.append({"id": pid, "course": code, "n": 1, "message": msg})
        out["items"].append({"id": pid, "student": r["code"], "name": r["name"], "level": r["level"], "weak": weak,
                             "plan": [d["date"] for d in plan["days"]], "message": msg})
    return out
