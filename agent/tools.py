"""The agent's tools: thin wrappers around Masar's existing functions (nothing is re-implemented).

Safety rules built into every tool:
* the student is ALWAYS the signed-in person (ctx.student); no tool takes a student name or code from the model,
  so a student can never read another student's data, whatever the model writes;
* a course must be one the person may use (a student's registered courses, a doctor's own courses);
* doctor tools (class levels, alert proposals) run only for staff who manage the course; they read, never change grades;
* notify is only PROPOSED (propose_alert): nothing is sent until the doctor presses Approve.
Every tool returns small JSON. The loop logs each call (agent/trace.py).

ctx (built by app.py for each message) carries: role, user, student, courses, course, lang, state(code), method(code),
course_title(code), course_students(code), course_risk(code), image (bytes or None), today, memory, sources, actions."""
import datetime as _d
import random
import re
import secrets

import pandas as pd

import config
from core import examdate, schedule, mastery as M, events
from core.logger import log_to_excel, read_sheet
from core import plan as planlib


class ToolError(Exception):
    pass


IMAGE_MIN_CONF = 0.70


# ------------------------------------------------------------------ helpers
def resolve_course(ctx, value):
    """A course code or name the model wrote -> one of the courses this person may use."""
    v = str(value or "").strip()
    if not v:
        return ctx.course
    allowed = ctx.courses or []
    up = v.upper()
    if up in allowed:
        return up
    low = v.lower()
    for c in allowed:
        t = (ctx.course_title(c, "en") or "").lower()
        ta = (ctx.course_title(c, "ar") or "").lower()
        if low in t or (ta and low in ta) or any(w and w in t for w in low.split() if len(w) > 3):
            return c
    raise ToolError(f"course '{v}' is not one of your courses: {', '.join(allowed)}")


def _need(ctx, *roles):
    if ctx.role not in roles:
        raise ToolError("this tool is not available for your account")


def _topics(ctx, code):
    t = ctx.state(code)["topics"]
    ar = ctx.lang == "ar"
    return [(r.topic, (r.name_ar if ar and r.name_ar else r["name"])) for _, r in t.iterrows()]


def _lec_no(topic):
    m = re.search(r"(\d+)", str(topic))
    return int(m.group(1)) if m else None


def _mastery(ctx, code):
    rows = [a for a in read_sheet("Answers") if a.get("student_code") == ctx.student and a.get("course") == code]
    st = ctx.state(code)
    return M.replay(rows, st.get("mastery_map") or st["qid_topic"]), len(rows)


def _cite(h):
    return f"L{h['lecture']} · S{h['slide']}"


def _strip_answer_marks(text):
    """Old banks show the answer of true/false questions inside the text ("( ) True ✔ ( ) False"): never show it."""
    from core import exams as EX
    return EX.strip_marks(text)


# ------------------------------------------------------------------ student / content tools
def search_slides(ctx, course=None, query=""):
    """Masar's slide search with its "Not found in the course" gate, plus the topic classifier."""
    code = resolve_course(ctx, course)
    q = str(query or "").strip()[:300]
    if not q:
        raise ToolError("query is empty")
    st = ctx.state(code)
    found, hits = st["engine"].search(q, method=ctx.method(code))
    topic, conf = st["clf"].predict(q)
    if not found or not hits:
        return {"course": code, "found": False, "message": "Not found in the course slides"}
    out = []
    for h in hits[:3]:
        c = _cite(h)
        if c not in ctx.sources:
            ctx.sources.append(c)
        out.append({"source": c, "lecture_title": str(h.get("lecture_title") or ""), "text": str(h["text"])[:500], "score": h["score"]})
    names = dict(_topics(ctx, code))
    return {"course": code, "found": True, "topic": names.get(topic, topic), "confidence": round(float(conf), 2), "slides": out}


def get_mastery(ctx, course=None):
    """The signed-in student's level per lecture/topic (same model as the Progress page)."""
    _need(ctx, "student")
    code = resolve_course(ctx, course)
    m, n = _mastery(ctx, code)
    rows = [{"topic": t, "name": name, "level": round(m.get(t, 0.0) * 100), "colour": M.colour(m.get(t, 0.0)),
             "practised": t in m} for t, name in _topics(ctx, code)]
    if n == 0:                                                 # nothing practised yet: there is no "weakest", say so
        return {"course": code, "answers": 0, "no_data": True, "topics": rows, "weakest": [],
                "message": "The student has not answered any question yet, so there are NO levels. Say there is no data yet; do not name weak lectures."}
    weakest = sorted(rows, key=lambda r: (r["level"], not r["practised"]))[:3]
    return {"course": code, "answers": n, "topics": rows, "weakest": [r["name"] for r in weakest]}


def get_exam_date(ctx, course=None):
    """The exam the countdown counts to: the student's own date, else the next exam the doctor scheduled."""
    _need(ctx, "student")
    code = resolve_course(ctx, course)
    today = ctx.today or _d.date.today()
    own = examdate.get(ctx.student, code)
    if own and own >= today:
        return {"course": code, "date": own.isoformat(), "days_left": (own - today).days, "source": "student"}
    nxt = next((r for r in schedule.for_courses([code]) if r["when"][:10] >= today.isoformat()), None)
    if nxt:
        day = _d.date.fromisoformat(nxt["when"][:10])
        return {"course": code, "date": day.isoformat(), "days_left": (day - today).days, "source": "doctor", "title": nxt.get("title", "")}
    return {"course": code, "date": None, "exam_known": False,
            "message": "NO exam date is set. Do NOT state, guess or imply any exam date or days left. Tell the student none is set and ask for it (or offer a general plan)."}


def set_exam_date(ctx, course=None, date=None, days_from_now=None):
    """Save the student's own exam date (the countdown on his home page)."""
    _need(ctx, "student")
    code = resolve_course(ctx, course)
    today = ctx.today or _d.date.today()
    try:
        day = (today + _d.timedelta(days=int(days_from_now))) if days_from_now not in (None, "") else _d.date.fromisoformat(str(date))
    except (TypeError, ValueError):
        raise ToolError("give date as YYYY-MM-DD or days_from_now as a number")
    if day <= today or day > today + _d.timedelta(days=365):
        raise ToolError("the exam date must be after today and within a year")
    examdate.set_(ctx.student, code, day)
    return {"course": code, "date": day.isoformat(), "days_left": (day - today).days, "saved": True}


def build_plan(ctx, course=None, days=None, focus=None):
    """Day-by-day plan from the weakest topics up to the exam (Masar's study-plan model). Saved in the agent memory."""
    _need(ctx, "student")
    code = resolve_course(ctx, course)
    m, _ = _mastery(ctx, code)
    topics = _topics(ctx, code)
    if focus:                                                  # the agent may put chosen topics first
        f = {str(x).lower() for x in (focus if isinstance(focus, list) else [focus])}
        topics = sorted(topics, key=lambda t: 0 if (t[0].lower() in f or t[1].lower() in f or f"l{_lec_no(t[0])}" in f) else 1)
    today = ctx.today or _d.date.today()
    ex = examdate.get(ctx.student, code)
    if days not in (None, ""):
        try:
            ex = today + _d.timedelta(days=max(1, min(int(days), 90)))
        except (TypeError, ValueError):
            pass
    dm = int((getattr(ctx, "prefs", None) or {}).get("daily_min") or 0)
    per_day = max(1, min(dm // 30, 4)) if dm else 2                  # the daily goal sets how many topics a day (about 30 min each)
    p = planlib.study_plan(m, topics, ex if ex and ex > today else None, today=today, per_day=per_day, max_days=int(days or 7) if not ex else 14)
    plan = {"course": code, "exam": p["exam"], "days_left": p["days_left"], "minutes_per_day": dm or None,
            "days": [{"date": d["date"], "review": d["review"], "topics": [f"{t['name']} ({t['pct']}%)" for t in d["topics"]]} for d in p["days"]]}
    ctx.memory["plan"] = plan
    ctx.memory["goal"] = ctx.memory.get("goal") or f"exam {code} {p['exam']}"
    return plan


def add_calendar_event(ctx, date=None, title=None, course=None, note="", from_plan=False, from_semester=False):
    """Add study sessions to the student's own calendar: one event, every day of the current plan (from_plan=true),
    or every block of the all-courses semester plan (from_semester=true)."""
    _need(ctx, "student")
    added = []
    pf = getattr(ctx, "prefs", None) or {}
    at = {"morning": "09:00", "evening": "19:00"}.get(pf.get("study_time"), "")
    mins = f" · ~{pf['daily_min']} min/day" if pf.get("daily_min") else ""
    if from_semester:
        sp = ctx.memory.get("semester")
        if not sp:
            raise ToolError("no semester plan yet: call build_semester_plan first")
        for d in sp["days"]:
            for b in d["blocks"]:
                added.append(events.add(ctx.user, d["date"], ("Review: " if b.get("review") else "Study: ") + b["name"], course=b["course"],
                                        time=at, note="Masar semester plan" + mins))
        return {"added": len(added), "courses": sorted({b["course"] for d in sp["days"] for b in d["blocks"]})}
    if from_plan:
        p = ctx.memory.get("plan")
        if not p:
            raise ToolError("no plan yet: call build_plan first")
        for d in p["days"]:
            t = ("Review: " if d["review"] else "Study: ") + ", ".join(x.rsplit(" (", 1)[0] for x in d["topics"][:3])
            added.append(events.add(ctx.user, d["date"], t, course=p["course"], time=at, note="Masar study plan" + mins))
        return {"added": len(added), "dates": [e["date"] for e in added]}
    try:
        day = _d.date.fromisoformat(str(date))
    except (TypeError, ValueError):
        raise ToolError("date must be YYYY-MM-DD")
    if not title:
        raise ToolError("title is empty")
    code = resolve_course(ctx, course) if course else ctx.course
    e = events.add(ctx.user, day.isoformat(), str(title), course=code, time=at, note=str(note or ""))
    return {"added": 1, "event": {"date": e["date"], "title": e["title"]}}


def get_courses_overview(ctx):
    """One line per registered course: overall level, exam date and days left, weakest topics. Read only."""
    _need(ctx, "student")
    rows = []
    for code in ctx.courses or []:
        m, n = _mastery(ctx, code)
        tp = _topics(ctx, code)
        lv = [m.get(t, 0.0) for t, _ in tp]
        ex = get_exam_date(ctx, code)
        weak = sorted(tp, key=lambda t: m.get(t[0], 0.0))[:3]
        rows.append({"course": code, "title": ctx.course_title(code, "en"), "level": round(100 * sum(lv) / len(lv)) if lv else 0,
                     "answers": n, "exam_date": ex.get("date"), "days_left": ex.get("days_left"), "weakest": [name for _, name in weak]})
    return {"today": (ctx.today or _d.date.today()).isoformat(), "courses": rows}


def build_semester_plan(ctx, days=7, blocks_per_day=None):
    """ONE plan across ALL registered courses: near exams and weak courses get more blocks (agent/semester.py). Saved in memory."""
    _need(ctx, "student")
    from agent import semester
    today = ctx.today or _d.date.today()
    courses = []
    for code in ctx.courses or []:
        m, _ = _mastery(ctx, code)
        tp = _topics(ctx, code)
        if not tp:
            continue
        ranked = sorted(tp, key=lambda t: m.get(t[0], 0.0))
        ranked = [t for t in ranked if m.get(t[0], 0.0) < 0.8] or ranked[:1]
        ex = get_exam_date(ctx, code)
        courses.append({"code": code, "title": ctx.course_title(code, "en"), "level": sum(m.get(t, 0.0) for t, _ in tp) / len(tp),
                        "exam": _d.date.fromisoformat(ex["date"]) if ex.get("date") else None,
                        "topics": [{"topic": t, "name": n, "pct": round(100 * m.get(t, 0.0))} for t, n in ranked]})
    if not courses:
        raise ToolError("no courses to plan")
    dm = int((getattr(ctx, "prefs", None) or {}).get("daily_min") or 0)
    try:
        nd = max(1, min(int(days), 14))
        nb = max(1, min(int(blocks_per_day), 4)) if blocks_per_day not in (None, "") else (max(1, min(dm // 45, 4)) if dm else 2)
    except (TypeError, ValueError):
        nd, nb = 7, 2
    plan = semester.allocate(courses, today=today, days=nd, blocks_per_day=nb)
    plan["minutes_per_day"] = dm or None
    ctx.memory["semester"] = plan
    ctx.memory["goal"] = ctx.memory.get("goal") or "balance study across all courses"
    return {"days": [{"date": d["date"], "blocks": [f"{b['course']}: {b['name']} ({b['pct']}%)" + (" [review]" if b["review"] else "") for b in d["blocks"]]}
                     for d in plan["days"]], "share": plan["share"]}


def _bank_items(code, lectures):
    """Multiple-choice questions of the course's exam bank, with their lecture (questions_labeled.csv, column n)."""
    from core import exams as EX
    P = config.course_paths(code)
    try:
        bank = EX.load_bank(code)["questions"]
    except Exception:                                          # noqa: BLE001
        bank = {}
    topic_of = {}
    if P.labeled.exists():
        lab = pd.read_csv(P.labeled)
        if {"n", "topic"} <= set(lab.columns):
            topic_of = {str(int(r.n)): r.topic for r in lab.itertuples() if str(r.n).isdigit()}
    out = []
    for k, q in bank.items():
        side = q.get("en") or {}
        if q.get("type") != "mcq" or not side.get("options"):
            continue
        t = topic_of.get(str(k))
        if lectures and _lec_no(t) not in lectures:
            continue
        try:
            ans = int(q.get("answer"))
        except (TypeError, ValueError):
            continue
        if 0 <= ans < len(side["options"]):
            out.append({"qid": f"B{k}", "topic": t, "q": _strip_answer_marks(side["q"]), "options": list(side["options"]),
                        "answer": ans, "lecture": _lec_no(t)})
    return out


def generate_quiz(ctx, course=None, lectures=None, n=5):
    """A short diagnostic quiz from the course's question bank, limited to the chosen lectures. Answers stay hidden."""
    _need(ctx, "student")
    code = resolve_course(ctx, course)
    lec = []
    for x in (lectures if isinstance(lectures, list) else ([lectures] if lectures else [])):
        v = _lec_no(x)
        if v:
            lec.append(v)
    n = max(1, min(int(n or 5), 10))
    pool = _bank_items(code, lec) or _bank_items(code, [])
    if not pool:
        raise ToolError("this course has no multiple-choice question bank")
    rnd = random.Random(secrets.randbits(32))
    if lec:                                                    # spread the questions over the chosen lectures
        by = {}
        for it in pool:
            by.setdefault(it["lecture"], []).append(it)
        for v in by.values():
            rnd.shuffle(v)
        items, i = [], 0
        while len(items) < n and any(by.values()):
            k = sorted(by)[i % len(by)]
            if by[k]:
                items.append(by[k].pop())
            i += 1
    else:
        items = rnd.sample(pool, min(n, len(pool)))
    quiz = {"id": secrets.token_hex(3), "course": code, "items": items, "made": _d.datetime.now().strftime("%Y-%m-%d %H:%M")}
    ctx.memory["quiz"] = quiz
    letters = "ABCDEFGH"
    return {"quiz_id": quiz["id"], "course": code, "questions": [
        {"no": i + 1, "lecture": it["lecture"], "question": it["q"], "options": {letters[j]: o for j, o in enumerate(it["options"])}}
        for i, it in enumerate(items)],
        "how_to_answer": "the student replies with the letters in order, e.g. 1A 2C 3B"}


def _parse_answers(raw, n):
    """'1A 2C 3B', 'A C B', ['A','C'] or {'1':'A'} -> list of option indexes (None when missing)."""
    letters = "ABCDEFGH"
    out = [None] * n
    if isinstance(raw, dict):
        pairs = [(int(re.sub(r"\D", "", str(k)) or 0), v) for k, v in raw.items()]
    elif isinstance(raw, list):
        pairs = list(enumerate(raw, 1))
    else:
        s = str(raw or "").upper()
        pairs = [(int(a), b) for a, b in re.findall(r"(\d+)\s*[\)\.\-:=]?\s*([A-H])\b", s)]
        if not pairs:
            pairs = list(enumerate(re.findall(r"\b([A-H])\b", s), 1))
    for no, v in pairs:
        if not 1 <= no <= n:
            continue
        v = str(v).strip().upper()
        if v[:1] in letters and (len(v) == 1 or not v[1:2].isalpha()):
            out[no - 1] = letters.index(v[:1])
        elif v.isdigit():
            out[no - 1] = int(v) - 1
    return out


def grade_quiz(ctx, answers=None, quiz_id=None):
    """Grade the open quiz, update the student's level (Answers table, like Practice) and point to the slide of each mistake."""
    _need(ctx, "student")
    quiz = ctx.memory.get("quiz")
    if not quiz or (quiz_id and quiz_id != quiz["id"]):
        raise ToolError("no open quiz: call generate_quiz first")
    code = quiz["course"]
    if code not in (ctx.courses or []):
        raise ToolError("not your course")
    items = quiz["items"]
    picked = _parse_answers(answers, len(items))
    if all(p is None for p in picked):
        raise ToolError("no answers found: give the letters, e.g. 1A 2C 3B")
    st = ctx.state(code)
    m, _ = _mastery(ctx, code)
    score, mistakes = 0, []
    for it, p in zip(items, picked):
        ok = p == it["answer"]
        score += int(ok)
        t = it["topic"]
        new = M.update(m.get(t, 0.0), ok, 0) if t else None
        if t:
            m[t] = new
        log_to_excel("Answers", {"student_code": ctx.student, "question_id": it["qid"], "topic": t or "", "correct": int(ok),
                                 "hints_used": 0, "mastery_after": new if new is not None else "", "course": code})
        if not ok:
            found, hits = st["engine"].search(it["q"] + " " + it["options"][it["answer"]], method=ctx.method(code))
            src = _cite(hits[0]) if found and hits else (f"L{it['lecture']}" if it["lecture"] else "")
            if src and src not in ctx.sources:
                ctx.sources.append(src)
            mistakes.append({"question": it["q"][:200], "your_answer": it["options"][p] if p is not None and p < len(it["options"]) else "no answer",
                             "correct": it["options"][it["answer"]], "slide": src})
    names = dict(_topics(ctx, code))
    levels = {names.get(t, t): round(v * 100) for t, v in m.items() if any(i["topic"] == t for i in items)}
    ctx.memory["quiz"] = None
    ctx.memory["last_quiz"] = {"course": code, "score": score, "total": len(items), "weak": [mm["slide"] for mm in mistakes]}
    return {"course": code, "score": score, "total": len(items), "mistakes": mistakes, "levels_now": levels}


def make_studio_item(ctx, course=None, lecture=None, kind="summary"):
    """Study Studio material for one lecture, built only from its slides: summary, flash cards, key terms or a quick quiz."""
    from core import studio as STU
    code = resolve_course(ctx, course)
    P = config.course_paths(code)
    if not P.passages.exists():
        raise ToolError("no slides for this course")
    passages = pd.read_csv(P.passages).fillna("")
    gl = pd.read_csv(P.glossary) if P.glossary.exists() else None
    lec = _lec_no(lecture) if lecture not in (None, "", "all") else None
    kit = STU.build(passages, ctx.state(code)["topics"], gl, lecture=lec, lang="en", course_title=ctx.course_title(code, "en"))
    kind = str(kind or "summary").lower()
    base = {"course": code, "lecture": kit.get("lecture"), "title": kit.get("title", "")}
    # the Studio extracts little from some slide decks: then each slide's own first lines are the summary / cards
    rows = passages[passages["lecture"] == lec].sort_values("slide") if lec else passages.head(0)
    def lines(r):
        t = re.sub(r"\s+", " ", str(r.get("display") or r["text"])).strip()
        t = re.sub(r"^.*?\bOF \d+\s+", "", t) if r["slide"] == 1 else t      # drop the deck's title banner
        return t
    def first(t, n=28):
        w = t.split()
        return " ".join(w[:n]) + ("…" if len(w) > n else "")
    if lec:
        c = f"L{lec}"
        if c not in ctx.sources:
            ctx.sources.append(c)
    if (kind.startswith("flash") or kind == "cards") and len(kit.get("cards") or []) < 3 and len(rows):
        return {**base, "cards": [{"front": " ".join(lines(r).split()[:5]), "back": first(" ".join(lines(r).split()[5:]), 30),
                                   "source": f"L{lec} · S{int(r['slide'])}"} for _, r in rows.head(8).iterrows()]}
    if kind.startswith("flash") or kind == "cards":
        return {**base, "cards": [{"front": c.get("front", ""), "back": str(c.get("back", ""))[:200], "source": f"L{c.get('lecture')} · S{c.get('slide')}"}
                                  for c in (kit.get("cards") or [])[:8]]}
    if kind.startswith("term"):
        return {**base, "terms": [{"term": t.get("term"), "meaning": str(t.get("definition", ""))[:200], "source": f"L{t.get('lecture')} · S{t.get('slide')}"}
                                  for t in (kit.get("terms") or [])[:10]]}
    if kind.startswith("quiz"):
        return {**base, "quiz": [{"q": q.get("q"), "options": q.get("options")} for q in (kit.get("quiz") or [])[:5]]}
    if not kit.get("summary") and len(rows):
        return {**base, "summary": [{"text": first(lines(r)), "source": f"L{lec} · S{int(r['slide'])}"} for _, r in rows.head(8).iterrows()]}
    return {**base, "summary": [{"text": str(x.get("text", x) if isinstance(x, dict) else x)[:300],
                                 "source": f"L{x.get('lecture')} · S{x.get('slide')}" if isinstance(x, dict) else ""}
                                for x in (kit.get("summary") or [])[:8]]}


def read_image_ocr(ctx):
    """Text inside the photo the student sent with this message (Tesseract OCR, English + Arabic)."""
    from core import photoq
    if not ctx.image:
        raise ToolError("no photo was sent with this message")
    if "ocr" in ctx.cache:
        return {"text": ctx.cache["ocr"][:1200]}
    if not photoq.available():
        raise ToolError("photo reading (OCR) is not installed on this server")
    try:
        text = photoq.read(ctx.image)
    except Exception as e:                                     # noqa: BLE001
        raise ToolError(f"could not read the photo ({type(e).__name__})")
    ctx.cache["ocr"] = text
    return {"text": text[:1200], "characters": len(text)}


def recognize_slide(ctx):
    """Which course and lecture the photo comes from (Masar's image model: OCR text -> P(course) x P(lecture | course))."""
    from core import photorouter
    text = ctx.cache.get("ocr")
    if text is None:
        text = read_image_ocr(ctx)["text"]
    g = photorouter.guess(text, set(ctx.courses or []))
    if not g:
        ctx.image_conf = 0.0
        return {"recognised": False, "confidence": 0.0, "message": "the photo could not be matched to a lecture"}
    conf = round(float(g["p_course"]), 2)
    ctx.image_conf = conf
    if conf < IMAGE_MIN_CONF:
        return {"recognised": False, "confidence": conf,
                "message": "confidence below 70%: ask the student for a clearer photo or the slide title; do not guess"}
    return {"recognised": True, "course": g["course"], "course_title": ctx.course_title(g["course"], "ar" if ctx.lang == "ar" else "en"), "lecture": g["lecture"],
            "confidence": conf, "lecture_confidence": round(float(g["p"]), 2)}


# ------------------------------------------------------------------ doctor tools (Monitor)
def get_class_mastery(ctx, course=None):
    """Students of one of the doctor's courses who need attention (low level or inactive) — read only."""
    _need(ctx, "doctor", "admin")
    code = resolve_course(ctx, course)
    studs = ctx.course_students(code)
    pf = getattr(ctx, "prefs", None) or {}
    risk = ctx.course_risk(code, low=pf.get("warn_level"), days=pf.get("warn_days")) if pf else ctx.course_risk(code)
    return {"course": code, "students": len(studs), "thresholds": {"level_below": pf.get("warn_level", 40), "inactive_days": pf.get("warn_days", 7)},
            "falling_behind": [{"student_id": r["code"], "name": r["name"], "level": r["level"], "days_inactive": r["days"],
                                "reasons": r["reasons"]} for r in risk[:30]]}


def propose_alert(ctx, course=None, student_ids=None, message="", send_email=False):
    """PROPOSE a notification (and optionally an e-mail) to some students of the course. Nothing is sent until the doctor presses Approve."""
    _need(ctx, "doctor", "admin")
    code = resolve_course(ctx, course)
    allowed = {s["code"] for s in ctx.course_students(code)}
    ids = [str(x) for x in (student_ids or []) if str(x) in allowed]
    if not ids:
        raise ToolError("no student of this course in the list (use the student_id values from get_class_mastery)")
    msg = str(message or "").strip()[:400]
    if not msg:
        raise ToolError("message is empty")
    sid = secrets.token_hex(4)
    ctx.memory["pending"][sid] = {"course": code, "students": ids, "message": msg, "made": _d.datetime.now().strftime("%Y-%m-%d %H:%M"),
                                  "email": bool(send_email)}
    ctx.proposals.append({"id": sid, "course": code, "n": len(ids), "message": msg, "email": bool(send_email)})
    return {"proposal_id": sid, "students": len(ids), "email_too": bool(send_email), "status": "waiting for the doctor's approval — not sent"}


def run_early_warning(ctx, course=None):
    """Early-warning loop for a course now: Monitor finds students falling behind, Planner builds each a recovery plan, a writer drafts a
    kind message. Everything waits for the doctor's Approve; nothing is sent."""
    _need(ctx, "doctor", "admin")
    from agent import pipeline
    code = resolve_course(ctx, course)
    run = pipeline.run(ctx, code)
    return {"course": code, "students_found": run["found"], "reminders_ready": len(run["items"]), "already_waiting": run.get("already_waiting", 0),
            "students": [{"name": i["name"], "weak": i["weak"], "message": i["message"]} for i in run["items"]]}


def contact_doctor(ctx, message="", course=None, doctor=None):
    """Student only: Rafiq writes to the course doctor in Chat AS the student's agent (an excuse, a question about an exam). Runs through the same care module
    as the automatic path, so the student always sees exactly what was sent."""
    _need(ctx, "student")
    msg = str(message or "").strip()[:300]
    if not msg:
        raise ToolError("message is empty")
    if getattr(ctx, "care_send", None) is None:
        raise ToolError("not available here")
    res = ctx.care_send(msg, resolve_course(ctx, course) if course else None, str(doctor).strip()[:60] if doctor else None)
    return {"sent": res["kind"] in ("excuse", "message"), "result": res["kind"], "student_sees": res["answer"]}


def wellbeing_support(ctx, level="support", message=""):
    """Student only. The model judged that the student is struggling emotionally in words the care module's rules did not catch.
    level 'support' -> the support unit / hotline text; level 'crisis' -> the same urgent alert to the admin and the doctors as the automatic path."""
    _need(ctx, "student")
    if getattr(ctx, "care_wellbeing", None) is None:
        raise ToolError("not available here")
    lvl = "crisis" if str(level).lower() == "crisis" else "support"
    res = ctx.care_wellbeing(lvl, str(message or "")[:300])
    return {"level": lvl, "alert_sent": lvl == "crisis", "student_sees": res["answer"]}


def open_page(ctx, name=""):
    """Open a Masar page (Rafiq layer 1 understands page names in English, Arabic and Franco)."""
    from core import assistant
    r = assistant.reply(str(name)[:120], "staff" if ctx.role in ("doctor", "admin") else "student", ctx.allowed, None, ctx.lang)
    acts = [a for a in r["actions"] if a.get("endpoint")]
    if not r["matched"] or not acts:
        return {"opened": False, "message": "no page with that name"}
    for a in acts[:2]:
        if a not in ctx.actions:
            ctx.actions.append(a)
    return {"opened": True, "page": acts[0]["label"]}


# ------------------------------------------------------------------ catalogue (JSON schemas for function calling)
def _p(props, req=()):
    return {"type": "object", "properties": props, "required": list(req)}


COURSE = {"type": "string", "description": "course code (e.g. CTRL) or name; omit for the current course"}

TOOLS = {
    "search_slides": (search_slides, ("student", "doctor", "admin"), "Search the course slides. The ONLY source for content answers. "
                      "Write the query in ENGLISH course terms (translate Arabic/Franco first). Returns slides with source 'L<lecture> · S<slide>' or found=false.",
                      _p({"course": COURSE, "query": {"type": "string"}}, ["query"])),
    "get_mastery": (get_mastery, ("student",), "The signed-in student's level (0-100) per lecture/topic and the weakest topics.",
                    _p({"course": COURSE})),
    "get_exam_date": (get_exam_date, ("student",), "The student's exam date for a course and days left.", _p({"course": COURSE})),
    "set_exam_date": (set_exam_date, ("student",), "Save the student's exam date (YYYY-MM-DD, or days_from_now).",
                      _p({"course": COURSE, "date": {"type": "string"}, "days_from_now": {"type": "integer"}})),
    "build_plan": (build_plan, ("student",), "Build a day-by-day study plan to the exam from the weakest topics. focus = topics/lectures to put first.",
                   _p({"course": COURSE, "days": {"type": "integer"}, "focus": {"type": "array", "items": {"type": "string"}}})),
    "add_calendar_event": (add_calendar_event, ("student",), "Add study sessions to the student's calendar: from_plan=true adds every day of the plan; "
                           "from_semester=true adds every block of the all-courses semester plan; or one event with date + title.",
                           _p({"from_plan": {"type": "boolean"}, "from_semester": {"type": "boolean"}, "date": {"type": "string"},
                               "title": {"type": "string"}, "course": COURSE, "note": {"type": "string"}})),
    "get_courses_overview": (get_courses_overview, ("student",), "All the student's courses at once: level, exam date, days left, weakest topics.", _p({})),
    "build_semester_plan": (build_semester_plan, ("student",), "ONE study plan across all registered courses, balancing exam dates and weak "
                            "courses. days (1-14), blocks_per_day (1-4).", _p({"days": {"type": "integer"}, "blocks_per_day": {"type": "integer"}})),
    "generate_quiz": (generate_quiz, ("student",), "Make a short multiple-choice quiz from the question bank for chosen lectures (e.g. [2,5,6]).",
                      _p({"course": COURSE, "lectures": {"type": "array", "items": {"type": "integer"}}, "n": {"type": "integer"}})),
    "grade_quiz": (grade_quiz, ("student",), "Grade the open quiz from the student's letters (e.g. '1A 2C 3B'); updates levels; gives the slide of each mistake.",
                   _p({"answers": {"type": "string"}, "quiz_id": {"type": "string"}}, ["answers"])),
    "make_studio_item": (make_studio_item, ("student", "doctor", "admin"), "Study Studio material for a lecture: kind = summary | flashcards | terms | quiz.",
                         _p({"course": COURSE, "lecture": {"type": "integer"}, "kind": {"type": "string", "enum": ["summary", "flashcards", "terms", "quiz"]}})),
    "read_image_ocr": (read_image_ocr, ("student",), "Read the text in the photo the student sent with this message.", _p({})),
    "recognize_slide": (recognize_slide, ("student",), "Find the course and lecture of the photo, with a confidence. Below 0.70: ask for a clearer photo.", _p({})),
    "get_class_mastery": (get_class_mastery, ("doctor", "admin"), "Students of the doctor's course who are falling behind (low level or inactive).",
                          _p({"course": COURSE})),
    "run_early_warning": (run_early_warning, ("doctor", "admin"), "Run the early-warning loop for a course now: finds students falling behind, "
                          "builds each a recovery plan and drafts a message. Nothing is sent before the doctor approves.", _p({"course": COURSE})),
    "propose_alert": (propose_alert, ("doctor", "admin"), "Propose a reminder (and with send_email=true also an e-mail) to chosen students. NOT sent until the doctor approves.",
                      _p({"course": COURSE, "student_ids": {"type": "array", "items": {"type": "string"}}, "message": {"type": "string"},
                          "send_email": {"type": "boolean", "description": "true when the doctor asks to ALSO e-mail the students"}},
                         ["student_ids", "message"])),
    "contact_doctor": (contact_doctor, ("student",), "Send a message in Chat to one of the student's OWN doctors on the student's behalf (a sickness excuse, a question, any note). "
                       "Pick the doctor by course, or by the doctor's username / name when the student names them. Use only when the student clearly wants a doctor told; the student sees exactly what was sent.",
                       _p({"message": {"type": "string", "description": "what to tell the doctor, in the student's words"}, "course": COURSE,
                           "doctor": {"type": "string", "description": "the doctor's username or name when the student gave one (must be a doctor of the student's courses)"}}, ["message"])),
    "wellbeing_support": (wellbeing_support, ("student",), "The student is struggling emotionally (sad, hopeless, panicking, overwhelmed, alone, or hints at hurting themselves) "
                          "in words the automatic care rules did not catch. level='support' gives the counselling unit and hotline; level='crisis' (any hint of self-harm or ending life) "
                          "ALSO alerts the admin and the doctors at once. Then answer warmly and do not coach studying.",
                          _p({"level": {"type": "string", "enum": ["support", "crisis"]}, "message": {"type": "string", "description": "what the student said, in their words"}}, ["level"])),
    "open_page": (open_page, ("student", "doctor", "admin"), "Give the user a button to open a site page (e.g. 'exams', 'progress', 'calendar').",
                  _p({"name": {"type": "string"}}, ["name"])),
}


def schemas(names, role):
    return [{"name": n, "description": TOOLS[n][2], "parameters": TOOLS[n][3]} for n in names if n in TOOLS and role in TOOLS[n][1]]


def call(ctx, name, args):
    """Run one tool. Errors come back as {"error": ...} so the model can re-plan instead of crashing."""
    if name not in TOOLS:
        return {"error": f"unknown tool {name}"}
    fn, roles, _, schema = TOOLS[name]
    if ctx.role not in roles:
        return {"error": "this tool is not available for your account"}
    args = {k: v for k, v in (args or {}).items() if k in schema["properties"]}
    try:
        return fn(ctx, **args)
    except ToolError as e:
        return {"error": str(e)}
    except Exception as e:                                     # noqa: BLE001
        return {"error": f"tool failed: {type(e).__name__}"}
