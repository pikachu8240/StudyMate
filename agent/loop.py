"""The agent loop: plan -> call tool(s) -> observe -> re-plan, at most `max_steps` model calls per message.

run(text, ctx) returns {"ok", "answer", "agent", "steps": [{"tool", "label", "ok", "detail"}], "actions", "proposals", "fallback"}.
fallback=True (with ok=False) tells the caller to answer with layer 1 instead: AI switched off / not set up / provider error /
daily limit reached."""
import json
import time
import datetime as _d

from agent import agents, guard, llm, memory, settings, tools, trace, usage

# what the Rafiq window shows for each step (English, Arabic)
LABELS = {
    "search_slides": ("Searching the slides…", "بدوّر في الشرايح…"),
    "get_mastery": ("Checking your levels…", "بشوف مستواك…"),
    "get_exam_date": ("Checking your exam date…", "بشوف ميعاد امتحانك…"),
    "set_exam_date": ("Saving your exam date", "بحفظ ميعاد الامتحان"),
    "build_plan": ("Building your study plan…", "بعمل خطة المذاكرة…"),
    "add_calendar_event": ("Adding sessions to your calendar", "بضيف المواعيد للتقويم"),
    "generate_quiz": ("Preparing a short quiz…", "بجهز كويز قصير…"),
    "grade_quiz": ("Grading your answers…", "بصحح إجاباتك…"),
    "make_studio_item": ("Making study material…", "بعمل مادة للمذاكرة…"),
    "read_image_ocr": ("Reading the photo…", "بقرا الصورة…"),
    "recognize_slide": ("Finding the lecture of the photo…", "بحدد محاضرة الصورة…"),
    "get_class_mastery": ("Checking the class levels…", "بشوف مستوى الطلاب…"),
    "propose_alert": ("Preparing a reminder (needs your approval)", "بجهز تذكير (محتاج موافقتك)"),
    "get_courses_overview": ("Looking at all your courses…", "بشوف كل موادك…"),
    "build_semester_plan": ("Balancing a plan across your courses…", "بوزّع خطة على كل موادك…"),
    "run_early_warning": ("Running the early-warning loop…", "بشغّل حلقة الإنذار المبكر…"),
    "open_page": ("Finding the page…", "بدوّر على الصفحة…"),
}
CONTENT_TOOLS = {"search_slides", "read_image_ocr", "recognize_slide", "open_page"}


def _detail(name, res, ar):
    """One short line under the step card."""
    if "error" in res:
        return ("مشكلة: " if ar else "Problem: ") + str(res["error"])[:90]
    if name == "search_slides":
        return ("لقيت: " if ar else "Found: ") + ", ".join(s["source"] for s in res.get("slides", [])) if res.get("found") else (
            "مش موجود في الشرايح" if ar else "Not in the slides")
    if name == "get_mastery" and res.get("no_data"):
        return "لسه مفيش بيانات" if ar else "No data yet"
    if name == "get_mastery":
        return ("الأضعف: " if ar else "Weakest: ") + ", ".join(res.get("weakest", [])[:3])
    if name in ("get_exam_date", "set_exam_date"):
        return f"{res.get('date')} · {res.get('days_left')} " + ("يوم" if ar else "days") if res.get("date") else ("مفيش ميعاد" if ar else "No date set")
    if name == "build_plan":
        return f"{len(res.get('days', []))} " + ("أيام" if ar else "days")
    if name == "add_calendar_event":
        return f"{res.get('added', 0)} " + ("مواعيد اتضافت" if ar else "added")
    if name == "generate_quiz":
        return f"{len(res.get('questions', []))} " + ("أسئلة" if ar else "questions")
    if name == "grade_quiz":
        return f"{res.get('score')}/{res.get('total')}"
    if name == "recognize_slide":
        return (f"{res.get('course')} L{res.get('lecture')} · {round(100 * res.get('confidence', 0))}%" if res.get("recognised")
                else f"{round(100 * (res.get('confidence') or 0))}% — " + ("مش واضحة" if ar else "not clear"))
    if name == "get_class_mastery":
        return f"{len(res.get('falling_behind', []))} " + ("محتاجين متابعة" if ar else "need attention")
    if name == "get_courses_overview":
        return ", ".join(f"{c['course']} {c['level']}%" for c in res.get("courses", []))
    if name == "build_semester_plan":
        return ", ".join(f"{k} ×{v}" for k, v in res.get("share", {}).items())
    if name == "run_early_warning":
        return f"{res.get('reminders_ready', 0)} " + ("تذكير مستني موافقتك" if ar else "reminders waiting for approval")
    if name == "propose_alert":
        return f"{res.get('students')} " + ("طالب · مستني موافقتك" if ar else "students · waiting for approval")
    return ""


def _compact(res, limit=3500):
    s = json.dumps(res, ensure_ascii=False)
    return s if len(s) <= limit else s[:limit] + "…"


def run(text, ctx):
    d = settings.load()
    lang = guard.lang_of(text)
    pf = getattr(ctx, "prefs", None) or {}
    lang = {"egy": "ar", "msa": "ar", "en": "en"}.get(pf.get("reply_lang"), lang)       # the person's own language setting wins
    ar = lang == "ar"
    out = {"ok": False, "answer": "", "agent": "", "steps": [], "actions": [], "proposals": [], "fallback": True, "lang": lang}
    if not settings.ready(d):
        return out
    if d.get("daily_limit") and usage.today_count(ctx.user) >= int(d["daily_limit"]):
        out.update(answer=guard.msg("limit", lang), limit=True)
        return out
    turn = trace.new_turn()
    ctx.memory = memory.load(ctx.user)
    ctx.sources, ctx.actions, ctx.proposals, ctx.cache = [], [], [], {}
    ctx.image_conf, ctx.used_other_tools = None, False
    ctx.today = ctx.today or _d.date.today()

    # rule before any tool: a student never gets another student's data
    if guard.private_request(text, ctx.role):
        trace.step(ctx.user, turn, "guard", 0, "", {"q": text[:200]}, "refused: other student's data", 0, ctx.course)
        out.update(ok=True, fallback=False, agent="guard", answer=guard.msg("privacy", lang))
        if pf.get("remember", True):
            memory.remember_turn(ctx.user, text, out["answer"])
        return out

    agent = agents.choose(text, ctx.role, ctx.memory, ctx.image is not None)
    out["agent"] = agent
    trace.step(ctx.user, turn, agent, 0, "", {"q": text[:300]}, "message", 0, ctx.course)
    names = agents.AGENTS[agent]["tools"]
    schemas = tools.schemas(names, ctx.role)
    msgs = [{"role": "system", "content": agents.system_prompt(agent, ctx, d, lang)}]
    if pf.get("remember", True):
        msgs += [m for m in ctx.memory.get("history", []) if m.get("role") in ("user", "assistant")]
    msgs.append({"role": "user", "content": text})

    steps_max = max(1, min(int(d.get("max_steps") or 6), 6))
    answer, searched = None, False
    for n in range(1, steps_max + 1):
        last = n == steps_max
        r = llm.chat(msgs, None if last else schemas, user=ctx.user, kind="agent")
        if not r["ok"]:
            trace.step(ctx.user, turn, agent, n, "llm", {}, "error: " + r["code"], r["latency_ms"], ctx.course)
            if n == 1:
                return out                                       # nothing done yet: layer 1 answers
            break
        if not r["tool_calls"]:
            answer = r["text"]
            # the Tutor must look at the slides: if it answered without searching, search for it and let it answer again
            if agent == "tutor" and not searched and not ctx.used_other_tools and not ctx.image and not last:
                call = {"id": "auto_search", "name": "search_slides", "args": {"query": text}}
                msgs.append({"role": "assistant", "content": "", "tool_calls": [call]})
                res = _run_tool(ctx, turn, agent, n, call, ar, out)
                searched = True
                msgs.append({"role": "tool", "tool_call_id": call["id"], "name": call["name"], "content": _compact(res)})
                answer = None
                continue
            break
        msgs.append({"role": "assistant", "content": r["text"], "tool_calls": r["tool_calls"]})
        for call in r["tool_calls"][:4]:
            res = _run_tool(ctx, turn, agent, n, call, ar, out)
            searched = searched or call["name"] == "search_slides"
            msgs.append({"role": "tool", "tool_call_id": call["id"], "name": call["name"], "content": _compact(res)})
        for call in r["tool_calls"][4:]:                         # too many at once: tell the model they were skipped
            msgs.append({"role": "tool", "tool_call_id": call["id"], "name": call["name"], "content": '{"error": "skipped: max 4 tools per step"}'})
    if answer is None:
        answer = ""
    final = guard.finish(answer, ctx, agent, lang)
    if not final.strip():
        final = guard.msg("not_found", lang) if agent == "tutor" else ("تمام." if ar else "Done.")
    memory.save(ctx.user, ctx.memory)
    if pf.get("remember", True):
        memory.remember_turn(ctx.user, text, final)
    out.update(ok=True, fallback=False, answer=final, actions=ctx.actions, proposals=ctx.proposals, sources=ctx.sources)
    return out


def _run_tool(ctx, turn, agent, n, call, ar, out):
    t0 = time.time()
    res = tools.call(ctx, call["name"], call.get("args") or {})
    ms = int((time.time() - t0) * 1000)
    ok = "error" not in res
    if ok and call["name"] == "get_exam_date" and res.get("date") is None:
        ctx.exam_unknown = True                                 # the guard removes any exam date the model makes up
    if ok and call["name"] == "set_exam_date" and res.get("date"):
        ctx.exam_unknown = False
    if ok and call["name"] not in CONTENT_TOOLS:
        ctx.used_other_tools = True
    lab = LABELS.get(call["name"], (call["name"], call["name"]))[1 if ar else 0]
    out["steps"].append({"tool": call["name"], "label": lab, "ok": ok, "detail": _detail(call["name"], res, ar)})
    trace.step(ctx.user, turn, agent, n, call["name"], call.get("args") or {}, res, ms, ctx.course)
    return res
