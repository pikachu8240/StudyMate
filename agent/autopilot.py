"""Rafiq's daily loop: the agent works on its own, nobody has to press a button.

Once a day, for every course, Rafiq
  1. OBSERVES  each registered student (level, days without activity, exam date, the student's own goal),
  2. DECIDES   with plain rules written down in `decide()` (so a judge can read exactly why),
  3. ACTS      on low-risk steps by itself (a private study nudge or a congratulation to that student only),
  4. ESCALATES to the doctor when a student needs a human: one drafted message waits for Approve (agent/pipeline.py),
  5. LOGS      every decision with what it saw, what it chose, which tools it used and why  ->  data/agent_decisions.json.

Rafiq never writes to a third person by itself: anything addressed to someone other than the student stays a draft until the
doctor approves it. Nudges respect the student's quiet hours (held, not lost) and are limited to one per 2 days per student."""
import datetime as _d
import json
import secrets
import threading

import config
from agent import memory as agent_memory, pipeline, trace
from core import examdate, goals, insights, mastery as M, rafiq_prefs, schedule, students as students_db
from core.logger import read_sheet

NUDGE_EVERY_DAYS = 2          # at most one private nudge per student per this many days
EXAM_SOON = 14                # days: an exam this close with a low level is urgent
URGENT_LEVEL = 40             # %: below this and exam soon -> ask the doctor
KEEP = 2000                   # decisions kept
_LOCK = threading.Lock()

_T = {
    "en": {
        "nudge_title": "Rafiq: your study plan for today",
        "nudge_goal": "Your goal is {target}% in {course} by {day}; you are at {level}% ({days} days left). To stay on track aim for about +{pw} points a week. Start with: {first}.",
        "nudge_inactive": "You have not studied {course} for {n} days. A 20-minute session on {first} gets you going again.",
        "nudge_exam": "Your {course} exam is in {n} days and your level is {level}%. Focus on: {first}.",
        "nudge_low": "Your level in {course} is {level}%. A short practice on {first} will lift it.",
        "done_title": "Rafiq: goal reached",
        "done_body": "You reached your goal of {target}% in {course}. Well done — you can set a higher one in the Goals page.",
    },
    "ar": {
        "nudge_title": "رفيق: خطة مذاكرتك النهاردة",
        "nudge_goal": "هدفك {target}% في {course} قبل {day}؛ إنت دلوقتي على {level}% (فاضل {days} يوم). عشان تفضل ماشي صح حاول تزوّد حوالي {pw} نقطة في الأسبوع. ابدأ بـ: {first}.",
        "nudge_inactive": "بقالك {n} يوم ما ذاكرتش {course}. جلسة 20 دقيقة على {first} هترجّعك للإيقاع.",
        "nudge_exam": "امتحان {course} بعد {n} يوم ومستواك {level}%. ركّز على: {first}.",
        "nudge_low": "مستواك في {course} {level}%. تدريب قصير على {first} هيرفعه.",
        "done_title": "رفيق: حققت هدفك",
        "done_body": "وصلت لهدفك {target}% في {course}. شاطر! تقدر تحدد هدف أعلى من صفحة الأهداف.",
    },
}


def _file():
    return config.BASE_DIR / "data" / "agent_decisions.json"


def _last_file():
    return config.BASE_DIR / "data" / "autopilot_last.json"


def _read():
    try:
        return json.loads(_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _write(rows):
    _file().parent.mkdir(parents=True, exist_ok=True)
    tmp = _file().with_suffix(".tmp")
    tmp.write_text(json.dumps(rows[-KEEP:], ensure_ascii=False), encoding="utf-8")
    tmp.replace(_file())


def decisions(course=None, student=None, limit=100):
    """Newest first. course may be one code or a list of codes."""
    rows = _read()
    if course:
        cs = {course} if isinstance(course, str) else set(course)
        rows = [r for r in rows if r.get("course") in cs]
    if student:
        rows = [r for r in rows if r.get("student") == student]
    return rows[::-1][:limit]


def ran_today(today=None):
    try:
        return json.loads(_last_file().read_text(encoding="utf-8")).get("day") == (today or _d.date.today()).isoformat()
    except (OSError, ValueError):
        return False


def _mark(today, n):
    _last_file().parent.mkdir(parents=True, exist_ok=True)
    _last_file().write_text(json.dumps({"day": today.isoformat(), "decisions": n}), encoding="utf-8")


def _lang(student_code):
    return "en" if rafiq_prefs.get("s:" + student_code).get("reply_lang") == "en" else "ar"


def observe(code, student, answers, last_seen, tmap, topics, today):
    """What Rafiq sees about one student today."""
    rows = [a for a in answers if a.get("student_code") == student["code"]]
    m = M.replay(rows, tmap)
    level = round(sum(m.values()) / len(m) * 100) if (m and len(rows) >= insights.MIN_ANSWERS) else None
    last = last_seen.get(student["code"]) or insights._day(student.get("created"))
    own = examdate.get(student["code"], code)
    nxt = None
    if not own:
        n = next((r for r in schedule.for_courses([code]) if r["when"][:10] >= today.isoformat()), None)
        nxt = _d.date.fromisoformat(n["when"][:10]) if n else None
    exam = own or nxt
    weak = [n for t, n in sorted(topics, key=lambda x: m.get(x[0], 0.0))[:2]]
    g = goals.get(student["code"], code)
    return {"level": level, "inactive": (today - last).days if last else None, "exam_days": (exam - today).days if exam else None,
            "weak": weak, "goal": g, "goal_progress": goals.progress(g, level, today) if g else None}


def decide(o, warn_level, warn_days, last_nudge_days, goal_done_sent):
    """The rules. Returns (decision, why). decision: none | nudge | congratulate | escalate | wait.
    Reading order = priority. Kept short on purpose: every line is something a doctor could explain to a student."""
    gp = o["goal_progress"]
    low = o["level"] is not None and o["level"] < warn_level
    idle = o["inactive"] is not None and o["inactive"] >= warn_days
    urgent = o["exam_days"] is not None and 0 <= o["exam_days"] <= EXAM_SOON and (o["level"] is None or o["level"] < URGENT_LEVEL)
    if gp and gp["status"] == "reached":
        return ("none", "goal reached, already congratulated") if goal_done_sent else ("congratulate", "level reached the student's own goal")
    if not (low or idle or urgent or (gp and gp["status"] in ("behind", "late"))):
        return "none", "on track: active and above the warning level"
    if (idle and o["inactive"] >= 2 * warn_days) or (urgent and (o["level"] or 0) < URGENT_LEVEL and (idle or low)):
        why = "inactive for %d days (2x the warning limit)" % o["inactive"] if idle and o["inactive"] >= 2 * warn_days else \
              "exam in %d days and level %s%% is below %d%%" % (o["exam_days"], o["level"], URGENT_LEVEL)
        if last_nudge_days is None or last_nudge_days >= NUDGE_EVERY_DAYS:
            return "escalate", why + " -> private nudge + draft for the doctor"
        return "escalate", why + " -> draft for the doctor (nudged recently)"
    if last_nudge_days is not None and last_nudge_days < NUDGE_EVERY_DAYS:
        return "wait", "needs a nudge but one was sent %d day(s) ago" % last_nudge_days
    reasons = []
    if low:
        reasons.append("level %s%% < %d%%" % (o["level"], warn_level))
    if idle:
        reasons.append("%d days without activity" % o["inactive"])
    if urgent:
        reasons.append("exam in %d days" % o["exam_days"])
    if gp and gp["status"] in ("behind", "late"):
        reasons.append("behind the goal line (%s)" % gp["status"])
    return "nudge", ", ".join(reasons)


def _nudge_text(code, o, title, lang):
    T = _T[lang]
    first = ", ".join(o["weak"]) or "-"
    gp, g = o["goal_progress"], o["goal"]
    if g and gp and gp["status"] in ("behind", "late", "on_track") and o["level"] is not None:
        body = T["nudge_goal"].format(target=g["target"], course=title, day=g["day"], level=o["level"], days=max(gp["days_left"], 0),
                                      pw=gp["per_week"] if gp["per_week"] is not None else "-", first=first)
    elif o["exam_days"] is not None and 0 <= o["exam_days"] <= EXAM_SOON:
        body = T["nudge_exam"].format(course=title, n=o["exam_days"], level=o["level"] if o["level"] is not None else "-", first=first)
    elif o["inactive"] is not None and o["inactive"] >= 3:
        body = T["nudge_inactive"].format(course=title, n=o["inactive"], first=first)
    else:
        body = T["nudge_low"].format(course=title, level=o["level"] if o["level"] is not None else "-", first=first)
    return T["nudge_title"], body[:300]


def _send(ctx, key, kind, title, body, link):
    """Notify one student now, or hold it until his quiet hours end."""
    if rafiq_prefs.in_quiet(rafiq_prefs.get(key)):
        rafiq_prefs.defer({"to": key, "kind": kind, "title": title, "body": body, "link": link})
        return "held (quiet hours)"
    ctx.push([key], kind, title, body, link)
    return "sent"


def run_all(ctx, today=None, only=None, force=False):
    """One pass over all courses (or `only` = list of codes). ctx comes from app._autopilot_ctx().
    Returns {"run": id, "courses": n, "decisions": n, "nudges": n, "escalated": n, "congratulations": n}."""
    today = today or _d.date.today()
    if not force and ran_today(today):
        return {"run": None, "skipped": "already ran today"}
    run_id = secrets.token_hex(3)
    out = {"run": run_id, "courses": 0, "decisions": 0, "nudges": 0, "escalated": 0, "congratulations": 0, "held": 0}
    log = []
    answers_all, visits, questions = read_sheet("Answers"), read_sheet("Visits"), read_sheet("Questions")
    last_seen_all = {}
    for r in questions + answers_all + visits:
        d, c = insights._day(r.get("time")), r.get("student_code")
        if d and c:
            last_seen_all.setdefault(r.get("course"), {})
            ls = last_seen_all[r.get("course")]
            if c not in ls or d > ls[c]:
                ls[c] = d
    prior = _read()
    for code in ctx.course_codes():
        if only and code not in only:
            continue
        studs = list({x["code"]: x for x in ctx.course_students(code)}.values())      # one decision per student
        if not studs:
            continue
        out["courses"] += 1
        st = ctx.state(code)
        tmap = st.get("mastery_map") or st["qid_topic"]
        topics = [(r.topic, r["name"]) for _, r in st["topics"].iterrows()]
        answers = [a for a in answers_all if a.get("course") == code]
        title = ctx.course_title(code, "en")
        owner = ctx.owner(code) or "master"
        dprefs = rafiq_prefs.get("d:" + owner)
        warn_level, warn_days = int(dprefs.get("warn_level", 40)), int(dprefs.get("warn_days", 7))
        escalated = []
        for s in studs:
            o = observe(code, s, answers, last_seen_all.get(code, {}), tmap, topics, today)
            mine = [r for r in prior + log if r.get("student") == s["code"] and r.get("course") == code]
            every = [r for r in prior + log if r.get("student") == s["code"]]          # a student gets ONE private message per window, whatever the course
            nd = [r for r in every if r.get("action", "").startswith("nudge") or r.get("action", "").startswith("congrat")]
            last_nudge = (today - _d.date.fromisoformat(nd[-1]["day"])).days if nd else None
            done_sent = any(r.get("decision") == "congratulate" for r in mine)
            decision, why = decide(o, warn_level, warn_days, last_nudge, done_sent)
            lang = _lang(s["code"])
            action, tools = "-", ["monitor"]
            if decision in ("nudge", "escalate") and (decision == "nudge" or last_nudge is None or last_nudge >= NUDGE_EVERY_DAYS):
                t, body = _nudge_text(code, o, ctx.course_title(code, lang), lang)
                res = _send(ctx, "s:" + s["code"], "study", t, body, ctx.link("progress"))
                action, tools = "nudge student (%s)" % res, ["monitor", "planner", "notify_student"]
                out["nudges"] += 1
                out["held"] += res.startswith("held")
            elif decision == "congratulate":
                T = _T[lang]
                res = _send(ctx, "s:" + s["code"], "badge", T["done_title"], T["done_body"].format(target=o["goal"]["target"], course=ctx.course_title(code, lang)), ctx.link("goals"))
                action, tools = "congratulate student (%s)" % res, ["monitor", "notify_student"]
                out["congratulations"] += 1
            elif decision == "wait":
                action = "nothing (waiting)"
            if decision == "escalate":
                escalated.append(s["code"])
                tools = tools + ["propose_alert"]
                action = (action if action != "-" else "nothing to the student") + " + draft for doctor"
                out["escalated"] += 1
            if decision == "none":
                action = "nothing needed"
            row = {"id": secrets.token_hex(4), "run": run_id, "time": _d.datetime.now().strftime("%Y-%m-%d %H:%M"), "day": today.isoformat(),
                   "course": code, "course_title": title, "student": s["code"],
                   "name": ("%s %s" % (s.get("first", ""), s.get("last", ""))).strip() or s["code"],
                   "observed": {"level": o["level"], "inactive_days": o["inactive"], "exam_days": o["exam_days"], "weak": o["weak"],
                                "goal": ({"target": o["goal"]["target"], "day": o["goal"]["day"], "status": o["goal_progress"]["status"]} if o["goal"] else None)},
                   "decision": decision, "why": why, "action": action, "tools": tools}
            if decision == "wait" and last_nudge == 0:                # already messaged today: do not log the same wait again and again
                out["decisions"] -= 1
                continue
            log.append(row)
            if decision != "none":                                   # the AI-models trace shows only real steps
                trace.step("system", run_id, "monitor", 1, tools[-1], {"student": s["code"], "decision": decision}, why, 0, code)
        out["decisions"] += len(studs)
        if escalated:                                                # the pipeline drafts for ALL falling-behind students, one each, never stacked
            key = "d:" + owner
            mem = agent_memory.load(key)
            c2 = ctx.pipeline_ctx(code, mem)
            try:
                r = pipeline.run(c2, code, today=today)
                agent_memory.save(key, mem)
                if r["items"]:                                       # tell the doctor only when there is something new to approve
                    ctx.push(["d:" + owner], "study", ctx.doctor_title(code), ctx.doctor_body(len(r["items"])), ctx.link("early_warning"))
            except Exception as e:                                   # noqa: BLE001 - one course must never stop the others
                print("autopilot draft failed:", type(e).__name__, e)
    with _LOCK:
        _write(prior + log)
        _mark(today, len(log))
    return out
