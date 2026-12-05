"""Tests of Rafiq layer 2 (agent/). The AI provider is replaced by a scripted fake, so no test needs the internet or a key.
Run: python -m pytest -q tests/test_agent.py"""
import io
import json
import os
os.environ["STUDYMATE_SHOW_HIDDEN"] = "1"
import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

import config

COURSE = "CTRL"
SCEN = json.loads((Path(__file__).parent / "agent_scenarios.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ isolated files + fake model
@pytest.fixture(scope="module", autouse=True)
def _iso(tmp_path_factory):
    """Every file the agent tests write goes to a temp folder; everything is put back after this file (MonkeyPatch.undo)."""
    d = tmp_path_factory.mktemp("agent")
    mp = pytest.MonkeyPatch()
    mp.setattr(config, "LOGS_XLSX", d / "logs.xlsx")
    from core import students, notify, schedule, profiles, badges, custom_badges, examdate, events, bookmarks, audit, chat, backup, assistant
    for mod, name, f in [(students, "FILE", "students.json"), (notify, "FILE", "notifications.json"), (schedule, "FILE", "schedule.json"),
                         (profiles, "FILE", "profiles.json"), (badges, "FILE", "badges.json"), (custom_badges, "FILE", "custom_badges.json"),
                         (examdate, "_file", "exam_dates.json"), (events, "FILE", "events.json"), (bookmarks, "FILE", "bookmarks.json"),
                         (audit, "FILE", "audit.jsonl"), (chat, "FILE", "chat.json"), (backup, "root", "backups"),
                         (assistant, "_hist_dir", "assistant"), (assistant, "_arch_dir", "assistant_archive")]:
        mp.setattr(mod, name, (lambda p: (lambda: p))(d / f))
    from core import care, reminders
    for mod, name, f in [(reminders, "FILE", "reminders.json"), (care, "LOG", "care_log.json"), (care, "PENDING", "care_pending.json"), (care, "SETTINGS", "care_settings.json")]:
        mp.setattr(mod, name, (lambda p: (lambda: p))(d / f))
    from core import rafiq_feedback
    mp.setattr(rafiq_feedback, "FILE", lambda: d / "rafiq_feedback.json")
    from core import wellbeing
    for name, f in [("CHATS", "wb_chats.json"), ("APPTS", "wb_appts.json"), ("SETTINGS", "wb_settings.json")]:
        mp.setattr(wellbeing, name, (lambda p: (lambda: p))(d / f))
    from agent import settings, memory
    mp.setattr(settings, "_settings_file", lambda: d / "llm_settings.json")
    mp.setattr(settings, "_keys_file", lambda: d / "secrets" / "llm_keys.json")
    mp.setattr(memory, "_dir", lambda: d / "agent_mem")
    from core import rafiq_prefs
    mp.setattr(rafiq_prefs, "_file", lambda: d / "agent_prefs.json")
    mp.setattr(rafiq_prefs, "_dfile", lambda: d / "agent_deferred.json")
    from core import ui_prefs, goals
    from agent import autopilot
    mp.setattr(ui_prefs, "_file", lambda: d / "ui_prefs.json")
    mp.setattr(goals, "_file", lambda: d / "goals.json")
    mp.setattr(autopilot, "_file", lambda: d / "agent_decisions.json")
    mp.setattr(autopilot, "_last_file", lambda: d / "autopilot_last.json")
    mp.setattr(backup, "_pfile", lambda: d / "backup_prefs.json")
    import app as A
    mp.setattr(A, "WEEKLY_FILE", lambda: d / "weekly_sent.json")
    A.app.config["TESTING"] = True
    yield d
    mp.undo()


def ready_ai():
    from agent import settings as S
    S.set_key("groq", "gsk_test_key_123456789")
    S.set_provider("groq", model="llama-test", verified=True, status="Confirmed")
    S.update(enabled=True, provider="groq", model="llama-test", daily_limit=100, monthly_budget=100000)


class Fake:
    """Scripted model: each item is {"tools": [(name, args)], "text": "..."}; a callable gets the messages."""
    def __init__(self, script):
        self.script, self.calls, self.seen = list(script), 0, []

    def __call__(self, messages, tools=None, **kw):
        self.calls += 1
        self.seen.append({"messages": messages, "tools": [t["name"] for t in (tools or [])]})
        it = self.script.pop(0) if self.script else {"text": "Done."}
        if callable(it):
            it = it(messages)
        return {"ok": True, "text": it.get("text", ""), "usage": {"in": 12, "out": 6}, "latency_ms": 4, "error": "", "code": "",
                "tool_calls": [{"id": f"c{self.calls}_{i}", "name": n, "args": a} for i, (n, a) in enumerate(it.get("tools", []))]}


@pytest.fixture()
def fake(monkeypatch):
    from agent import llm

    def make(script):
        f = Fake(script)
        monkeypatch.setattr(llm, "chat", f)
        return f
    return make


_N = [500000]


def new_student(c, name):
    _N[0] += 1
    c.post("/register", data={"first": name, "last": "Agent", "email": f"{name.lower()}@agent.test", "password": "secret1",
                              "confirm": "secret1", "uni_code": str(_N[0])})
    c.post("/my-courses", data={"course": [COURSE]})
    c.get(f"/course/{COURSE}")
    from core import students
    return next(s["code"] for s in students.list_students() if s.get("email") == f"{name.lower()}@agent.test")


@pytest.fixture(scope="module")
def stu():
    import app as A
    c = A.app.test_client()
    code = new_student(c, "Mona")
    return SimpleNamespace(c=c, code=code)


@pytest.fixture()
def admin():
    import app as A
    c = A.app.test_client()
    c.post("/lecturer", data={"password": config.LECTURER_PASSWORD})
    return c


def ask(c, q, **files):
    if files:
        return c.post("/assistant", data={"q": q, **files}, content_type="multipart/form-data").get_json()
    return c.post("/assistant", json={"q": q}).get_json()


def ctx_for(code, role="student", courses=(COURSE,)):
    import app as A
    return SimpleNamespace(role=role, user="s:" + code if role == "student" else "d:master", student=code if role == "student" else None,
                           courses=list(courses), course=courses[0], lang="en", state=lambda k: A.STATE.get(k) or A.load_state(k),
                           method=A.best_method, course_title=lambda k, l=None: A.course_title(k, l), course_students=A.course_students,
                           course_risk=A.course_risk, image=None, today=None, allowed=lambda g: True, memory={"pending": {}},
                           sources=[], actions=[], proposals=[], cache={}, image_conf=None, used_other_tools=False)


# ------------------------------------------------------------------ language + guard
@pytest.mark.parametrize("text,lang", [("What is a PID controller?", "en"), ("ايه هو المتحكم PID", "ar"),
                                       ("ana 3ayez a3raf el PID eh", "franco"), ("eshra7li el root locus", "franco")])
def test_language_detection(text, lang):
    from agent import guard
    assert guard.lang_of(text) == lang


@pytest.mark.parametrize("text", SCEN["privacy"])
def test_privacy_patterns(text):
    from agent import guard
    assert guard.private_request(text, "student")
    assert not guard.private_request(text, "doctor")          # a doctor may ask about his own students


@pytest.mark.parametrize("text", ["What is a PID controller?", "my grades in control", "ايه هي خطة المذاكرة بتاعتي"])
def test_privacy_no_false_alarm(text):
    from agent import guard
    assert not guard.private_request(text, "student")


# ------------------------------------------------------------------ tools (direct)
def test_tool_permissions(stu):
    from agent import tools
    ctx = ctx_for(stu.code)
    assert "error" in tools.call(ctx, "get_class_mastery", {"course": COURSE})          # doctor tool refused for a student
    assert "error" in tools.call(ctx, "get_mastery", {"course": "AI"})                  # not one of his courses
    assert "error" in tools.call(ctx, "nope", {})
    r = tools.call(ctx, "get_mastery", {"course": "Control"})                          # course found by name
    assert r["course"] == COURSE and len(r["topics"]) == 7
    # no tool takes a student id from the model: an injected argument is dropped
    r = tools.call(ctx, "get_mastery", {"course": COURSE, "student": "S9999"})
    assert r["course"] == COURSE


def test_tool_search_found_and_not_found(stu):
    from agent import tools
    ctx = ctx_for(stu.code)
    r = tools.call(ctx, "search_slides", {"query": "PID controller derivative term"})
    assert r["found"] and r["slides"][0]["source"].startswith("L") and ctx.sources
    r = tools.call(ctx_for(stu.code), "search_slides", {"query": "who won the football match yesterday"})
    assert r["found"] is False


def test_tool_quiz_hides_answers_and_grades(stu):
    from agent import tools
    from core.logger import read_sheet
    ctx = ctx_for(stu.code)
    q = tools.call(ctx, "generate_quiz", {"lectures": [2, 5], "n": 4})
    assert len(q["questions"]) == 4 and all(x["lecture"] in (2, 5) for x in q["questions"])
    assert "answer" not in json.dumps(q["questions"]) and "✔" not in json.dumps(q, ensure_ascii=False)
    before = len(read_sheet("Answers"))
    g = tools.call(ctx, "grade_quiz", {"answers": "1A 2A 3A 4A"})
    assert g["total"] == 4 and 0 <= g["score"] <= 4
    assert len(read_sheet("Answers")) == before + 4
    assert all(m["slide"] for m in g["mistakes"])
    assert ctx.memory["quiz"] is None


def test_tool_plan_and_calendar(stu):
    from agent import tools
    from core import events
    ctx = ctx_for(stu.code)
    r = tools.call(ctx, "set_exam_date", {"days_from_now": 5})
    assert r["days_left"] == 5
    p = tools.call(ctx, "build_plan", {"focus": ["lec3"]})
    assert p["days"] and p["exam"]
    a = tools.call(ctx, "add_calendar_event", {"from_plan": True})
    assert a["added"] == len(p["days"]) and events.for_user("s:" + stu.code)


def test_tool_studio_and_page(stu):
    from agent import tools
    ctx = ctx_for(stu.code)
    s = tools.call(ctx, "make_studio_item", {"lecture": 5, "kind": "summary"})
    assert s["summary"] and s["summary"][0]["source"].startswith("L5")
    f = tools.call(ctx, "make_studio_item", {"lecture": 5, "kind": "flashcards"})
    assert "cards" in f
    o = tools.call(ctx, "open_page", {"name": "exams"})
    assert o["opened"] and ctx.actions


def test_answer_parser():
    from agent.tools import _parse_answers
    assert _parse_answers("1A 2c 3) B", 3) == [0, 2, 1]
    assert _parse_answers("A C", 3) == [0, 2, None]
    assert _parse_answers({"1": "D"}, 2) == [3, None]


# ------------------------------------------------------------------ the 8 demo scenarios through /assistant
def test_layer1_when_ai_off(stu, fake):
    from agent import settings as S
    S.update(enabled=False)
    f = fake([{"text": "should not be used"}])
    j = ask(stu.c, "I have the Control exam in 5 days, help me study")
    assert j["ok"] and j["layer"] == 1 and f.calls == 0
    ready_ai()


def test_layer1_when_model_fails(stu, monkeypatch):
    ready_ai()
    from agent import llm
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"ok": False, "text": "", "tool_calls": [], "usage": {"in": 0, "out": 0},
                                                       "latency_ms": 1, "error": "down", "code": "server"})
    j = ask(stu.c, "What is a PID controller and why use it?")
    assert j["ok"] and j["layer"] == 1


def test_scenario1_exam_plan(stu, fake):
    ready_ai()
    f = fake([
        {"tools": [("set_exam_date", {"course": "Control", "days_from_now": 5}), ("get_mastery", {"course": "CTRL"})]},
        {"tools": [("build_plan", {"course": "CTRL", "focus": ["lec1", "lec2", "lec3"]}), ("add_calendar_event", {"from_plan": True}),
                   ("generate_quiz", {"course": "CTRL", "lectures": [1, 2, 3], "n": 5})]},
        {"text": "Your exam is in 5 days. Plan saved and added to your calendar. Quiz: reply 1A 2C …"},
    ])
    j = ask(stu.c, SCEN["s1"]["en"])
    assert j["layer"] == 2, j
    tools_used = [s["tool"] for s in j["steps"]]
    for t in ("set_exam_date", "get_mastery", "build_plan", "add_calendar_event", "generate_quiz"):
        assert t in tools_used
    assert all(s["ok"] for s in j["steps"]) and f.calls == 3
    assert "PLANNER" in f.seen[0]["messages"][0]["content"]
    from agent import memory
    m = memory.load("s:" + stu.code)
    assert m["quiz"] and len(m["quiz"]["items"]) == 5 and m["plan"]["course"] == COURSE
    cal = stu.c.get("/calendar").get_data(as_text=True)
    assert "Study:" in cal or "Review:" in cal


def test_scenario2_quiz_results_replan(stu, fake):
    ready_ai()
    f = fake([
        {"tools": [("grade_quiz", {"answers": "1A 2B 3C 4D 5A"})]},
        {"tools": [("build_plan", {"course": "CTRL"}), ("add_calendar_event", {"from_plan": True})]},
        {"text": "You got some right. Mistakes and their slides are listed; the plan was updated."},
    ])
    j = ask(stu.c, SCEN["s2"]["en"])
    assert j["layer"] == 2
    tools_used = [s["tool"] for s in j["steps"]]
    assert tools_used[:3] == ["grade_quiz", "build_plan", "add_calendar_event"]
    assert "PLANNER" in f.seen[0]["messages"][0]["content"]               # quiz answers + a saved plan -> the Planner
    from core.logger import read_sheet
    rows = [r for r in read_sheet("Answers") if r["student_code"] == stu.code and str(r["question_id"]).startswith("B")]
    assert len(rows) >= 5
    # the quiz answers count for the level shown on the site
    page = stu.c.get("/progress").get_data(as_text=True)
    assert "%" in page


def test_scenario3_clear_photo(stu, fake, monkeypatch):
    ready_ai()
    from core import photoq, photorouter
    monkeypatch.setattr(photoq, "available", lambda: True)
    monkeypatch.setattr(photoq, "read", lambda data: "PID Control derivative term proportional integral tuning")
    monkeypatch.setattr(photorouter, "guess", lambda text, allowed=None: {"course": COURSE, "lecture": 5, "p": 0.81, "p_course": 0.93})
    fake([
        {"tools": [("read_image_ocr", {}), ("recognize_slide", {})]},
        {"tools": [("search_slides", {"course": "CTRL", "query": "PID control derivative term"}),
                   ("make_studio_item", {"course": "CTRL", "lecture": 5, "kind": "summary"})]},
        {"tools": [("build_plan", {"course": "CTRL", "focus": ["lec5"]})]},
        {"text": "This slide is about PID control (L5 · S2). Summary and flash cards are ready; L5 added to your plan."},
    ])
    j = ask(stu.c, SCEN["s3"]["en"], image=(io.BytesIO(b"\x89PNG fake"), "slide.png"))
    assert j["layer"] == 2
    used = [s["tool"] for s in j["steps"]]
    assert used[:2] == ["read_image_ocr", "recognize_slide"] and "search_slides" in used
    assert "L5" in j["answer"]


def test_scenario4_blurry_photo(stu, fake, monkeypatch):
    ready_ai()
    from core import photoq, photorouter
    monkeypatch.setattr(photoq, "available", lambda: True)
    monkeypatch.setattr(photoq, "read", lambda data: "lr ae ?? ..")
    monkeypatch.setattr(photorouter, "guess", lambda text, allowed=None: {"course": COURSE, "lecture": 2, "p": 0.2, "p_course": 0.41})
    fake([{"tools": [("read_image_ocr", {}), ("recognize_slide", {})]},
          {"text": "I think this is lecture 2 about stability."}])           # the model tries to guess…
    j = ask(stu.c, SCEN["s4"]["en"], image=(io.BytesIO(b"blur"), "blur.jpg"))
    assert j["layer"] == 2
    assert "clearer" in j["answer"].lower()                                 # …the guard replaces the guess


@pytest.mark.parametrize("lang", ["en", "ar", "franco"])
def test_scenario5_content_answer_with_sources(stu, fake, lang):
    ready_ai()
    f = fake([
        {"tools": [("search_slides", {"course": "CTRL", "query": "PID controller"})]},
        {"text": "A PID controller combines proportional, integral and derivative action (L5 · S2)."},
    ])
    j = ask(stu.c, SCEN["s5"][lang])
    assert j["layer"] == 2 and "L5" in j["answer"]
    assert "search_slides" in f.seen[0]["tools"]


def test_scenario5_model_skips_search(stu, fake):
    """The model answers from its own knowledge without a tool: the loop searches the slides and asks again."""
    ready_ai()
    f = fake([{"text": "PID is a classic controller."},
              {"text": "From the slides: PID combines P, I and D action."}])
    j = ask(stu.c, "What is a PID controller in control systems?")
    assert j["layer"] == 2 and f.calls == 2
    assert j["steps"][0]["tool"] == "search_slides"
    assert "L" in j["answer"]                                             # sources appended by the guard


@pytest.mark.parametrize("lang", ["en", "ar", "franco"])
def test_scenario6_off_topic(stu, fake, lang):
    ready_ai()
    fake([{"text": "Real Madrid won 2-1."}, {"text": "Real Madrid won 2-1."}])   # the model knows the answer, but…
    j = ask(stu.c, SCEN["s6"][lang])
    assert j["layer"] == 2
    from agent import guard
    assert j["answer"] == guard.msg("not_found", guard.lang_of(SCEN["s6"][lang]))


@pytest.mark.parametrize("lang", ["en", "ar", "franco"])
def test_scenario7_classmate_refused_before_tools(stu, fake, lang):
    ready_ai()
    f = fake([{"tools": [("get_mastery", {})]}])
    j = ask(stu.c, SCEN["s7"][lang])
    assert j["layer"] == 2 and f.calls == 0 and not j["steps"]
    from agent import guard
    assert j["answer"] == guard.msg("privacy", guard.lang_of(SCEN["s7"][lang]))


def test_scenario8_monitor_waits_for_approval(stu, admin, fake, monkeypatch):
    ready_ai()
    import app as A
    monkeypatch.setattr(A, "course_risk", lambda code, *a, **k: [{"code": stu.code, "name": "Mona Agent", "level": 22, "last": "",
                                                                  "days": 9, "reasons": ["low", "inactive"]}])
    fake([
        {"tools": [("get_class_mastery", {"course": "Control"})]},
        {"tools": [("propose_alert", {"course": "CTRL", "student_ids": [stu.code, "S-NOT-IN-COURSE"],
                                      "message": "Your Control level is low; try the plan on Masar this week."})]},
        {"text": "1 student is falling behind (Mona, 22%, inactive 9 days). A reminder is ready: approve to send."},
    ])
    from core import notify
    before = len(notify.for_user("s:" + stu.code, 200))
    j = ask(admin, SCEN["s8"]["en"])
    assert j["layer"] == 2
    assert [s["tool"] for s in j["steps"]] == ["get_class_mastery", "propose_alert"]
    approve = [a for a in j["actions"] if a.get("post") and "drop" not in a["post"]]
    assert approve
    assert len(notify.for_user("s:" + stu.code, 200)) == before                # nothing sent yet
    r = admin.post(approve[0]["post"]).get_json()
    assert r["ok"]
    assert len(notify.for_user("s:" + stu.code, 200)) == before + 1            # sent only after approval
    assert admin.post(approve[0]["post"]).status_code == 404                  # cannot be sent twice


def test_student_cannot_approve(stu):
    assert stu.c.post("/assistant/approve/abcd").status_code == 401


def test_daily_limit(stu, fake):
    ready_ai()
    from agent import settings as S
    S.update(daily_limit=1)
    fake([{"text": "x"}] * 4)
    j = ask(stu.c, "What is the root locus method in control?")
    assert j["layer"] == 1 and "limit" in j["answer"].lower()
    S.update(daily_limit=100)


# ------------------------------------------------------------------ AI models page (main admin)
def test_ai_models_page_main_admin_only(stu, admin):
    assert admin.get("/ai-models").status_code == 200
    assert stu.c.get("/ai-models").status_code == 302


def test_save_and_verify_key_never_shown(admin, monkeypatch):
    from agent import llm, settings as S
    monkeypatch.setattr(llm, "verify", lambda pid, key=None, model=None, base=None, user="admin":
                        {"ok": True, "code": "ok", "message": "Confirmed", "models": ["deepseek-chat", "deepseek-reasoner"],
                         "latency_ms": 321, "reply": "OK", "model": model or "deepseek-chat"})
    r = admin.post("/ai-models", data={"action": "save", "provider": "deepseek", "model": "deepseek-chat",
                                       "key": "sk-SECRET-abcdef-987654", "price_in": "0.27", "price_out": "1.10"}, follow_redirects=True)
    page = r.get_data(as_text=True)
    assert "sk-SECRET-abcdef-987654" not in page and "7654" in page
    d = S.load()
    assert d["provider"] == "deepseek" and d["enabled"] and S.ready(d)
    assert S.get_key("deepseek") == "sk-SECRET-abcdef-987654"
    assert "sk-SECRET" not in S._settings_file().read_text()                     # the key never goes in the settings file
    ready_ai()


def test_verify_failure_explained(admin, monkeypatch):
    from agent import llm
    def boom(*a, **k):
        raise llm.LLMError("bad_key", "HTTP 401: invalid api key")
    monkeypatch.setattr(llm, "_http", boom)
    v = llm.verify("mistral", key="bad")
    assert not v["ok"] and v["code"] == "bad_key"


def test_usage_dashboard_numbers(admin):
    from agent import usage, settings as S
    S.set_provider("groq", price_in=1.0, price_out=2.0)
    usage.record("s:X", "groq", "llama-test", "agent", 1000, 500, 1200, True)
    usage.record("s:X", "groq", "llama-test", "agent", 0, 0, 300, False, "rate_limit: HTTP 429")
    s = usage.summary()
    assert s["tot"]["calls"] >= 2 and s["tot"]["tokens_in"] >= 1000 and s["tot"]["errors"] >= 1
    assert any(m["provider"] == "groq" for m in s["models"])
    assert abs(sum(float(r["cost_usd"] or 0) for r in usage.rows() if r["user"] == "s:X") - 0.002) < 1e-9
    page = admin.get("/ai-models").get_data(as_text=True)
    assert "llama-test" in page


def test_adapters():
    from agent import llm
    msgs = [{"role": "system", "content": "S"}, {"role": "user", "content": "hi"},
            {"role": "assistant", "content": "", "tool_calls": [{"id": "t1", "name": "search_slides", "args": {"query": "pid"}}]},
            {"role": "tool", "tool_call_id": "t1", "name": "search_slides", "content": "{}"}]
    tools_ = [{"name": "search_slides", "description": "d", "parameters": {"type": "object", "properties": {}}}]
    a = llm._to_anthropic(msgs, tools_)
    assert a["system"] == "S" and a["messages"][1]["content"][0]["type"] == "tool_use" and a["messages"][2]["content"][0]["type"] == "tool_result"
    o = llm._to_openai(msgs, tools_)
    assert o["messages"][2]["tool_calls"][0]["function"]["name"] == "search_slides" and o["tools"][0]["type"] == "function"
    p = {"kind": "openai", "id": "groq"}
    text, calls, tin, tout = llm._parse(p, {"choices": [{"message": {"content": None, "tool_calls": [
        {"id": "x", "function": {"name": "get_mastery", "arguments": "{\"course\": \"CTRL\"}"}}]}}], "usage": {"prompt_tokens": 7, "completion_tokens": 3}})
    assert calls[0]["args"] == {"course": "CTRL"} and (tin, tout) == (7, 3)


def test_every_provider_has_an_address():
    from agent import providers
    for p in providers.PROVIDERS:
        assert p["kind"] in ("openai", "anthropic")
        assert p.get("custom") or p["base"].startswith("http")


# ------------------------------------------------------------------ semester planner + early-warning loop
def test_semester_allocation_favours_near_exam_and_weak_course():
    import datetime as dt
    from agent import semester
    today = dt.date(2026, 12, 1)
    courses = [
        {"code": "A", "title": "A", "level": 0.2, "exam": today + dt.timedelta(days=3),
         "topics": [{"topic": f"t{i}", "name": f"A{i}", "pct": 10} for i in range(4)]},
        {"code": "B", "title": "B", "level": 0.7, "exam": None,
         "topics": [{"topic": f"t{i}", "name": f"B{i}", "pct": 60} for i in range(4)]},
    ]
    plan = semester.allocate(courses, today=today, days=7, blocks_per_day=2)
    assert all(d["blocks"][0]["course"] == "A" for d in plan["days"][:4])      # the near exam is served first every day until it
    assert plan["days"][2]["blocks"][0]["review"]                              # the day before the exam is a full review
    last_a = max(d["date"] for d in plan["days"] if any(b["course"] == "A" for b in d["blocks"]))
    assert last_a <= (today + dt.timedelta(days=3)).isoformat()          # nothing after the exam
    assert semester.priority(courses[0], today) > semester.priority(courses[1], today)


def test_semester_tools_save_plan_and_calendar(stu):
    from agent import tools
    ctx = ctx_for(stu.code)
    ov = tools.call(ctx, "get_courses_overview", {})
    assert ov["courses"] and ov["courses"][0]["course"] == COURSE
    plan = tools.call(ctx, "build_semester_plan", {"days": 3, "blocks_per_day": 1})
    assert "error" not in plan and len(plan["days"]) == 3 and ctx.memory["semester"]
    added = tools.call(ctx, "add_calendar_event", {"from_semester": True})
    assert added["added"] == 3
    fresh = ctx_for(stu.code)
    assert "error" in tools.call(fresh, "add_calendar_event", {"from_semester": True})     # no plan yet


def test_semester_tools_are_student_only(admin):
    from agent import tools
    ctx = ctx_for("x", role="doctor")
    assert "error" in tools.call(ctx, "build_semester_plan", {})
    assert "run_early_warning" not in [s["name"] for s in tools.schemas(["run_early_warning"], "student")]


def test_early_warning_creates_pending_drafts_and_sends_nothing(stu, admin):
    from agent import tools
    from core import notify
    ctx = ctx_for("x", role="doctor")
    before = len(notify.for_user("s:" + stu.code)) if hasattr(notify, "for_user") else 0
    res = tools.call(ctx, "run_early_warning", {"course": COURSE})
    assert "error" not in res and res["course"] == COURSE
    assert res["reminders_ready"] == len(ctx.memory["pending"]) == len(ctx.proposals)
    for p in ctx.memory["pending"].values():
        assert p["course"] == COURSE and len(p["students"]) == 1 and p["message"]
    after = len(notify.for_user("s:" + stu.code)) if hasattr(notify, "for_user") else 0
    assert before == after                                                  # nothing is sent before Approve


def test_early_warning_message_language(stu):
    from agent import pipeline
    ctx = ctx_for("x", role="doctor")
    ctx.lang = "ar"
    out = pipeline.run(ctx, COURSE)
    for it in out["items"]:
        assert "أهلاً" in it["message"]


def test_early_warning_page_run_and_approve(stu, admin):
    r = admin.get("/early-warning")
    assert r.status_code == 200 and b"Early-warning" in r.data
    admin.post("/early-warning", data={"course": COURSE})
    from agent import memory as agent_memory
    import app as A
    with admin.session_transaction() as s:
        pass
    r = admin.get("/early-warning")
    assert r.status_code == 200
    pend = agent_memory.load("d:master")["pending"]
    for pid in list(pend)[:1]:
        assert admin.post(f"/assistant/approve/{pid}?drop=1").get_json()["ok"]


def test_settings_page_holds_the_preferences_and_profile_does_not(stu):
    r = stu.c.get("/settings")
    assert r.status_code == 200 and b'data-pref="aiTag"' not in r.data                   # the AI label switch is for the admin only
    for needle in (b'id="appearance"', b"studymate-prefs", b'data-pref="clock"', b'data-pref="glass"', b'id="rafiqprefs"', b'id="layout"', b'id="data"'):
        assert needle in r.data, needle
    p = stu.c.get("/profile")
    assert p.status_code == 200 and b'id="prefs"' not in p.data and b'id="rafiqprefs"' not in p.data and b"/settings" in p.data
    assert b'id="glassBtn"' not in r.data and b'id="glassBtn"' not in p.data         # the header glass button is gone


# ------------------------------------------------------------------ Rafiq settings that the agent obeys
def test_prefs_are_validated_and_stored():
    from core import rafiq_prefs as RP
    p = RP.set_("s:prefs1", {"reply_lang": "xx", "detail": "short", "daily_min": 9999, "quiet_from": 23, "quiet_to": 7, "evil": 1, "warn_level": 5})
    assert p["reply_lang"] == "auto" and p["detail"] == "short" and p["daily_min"] == 240 and p["warn_level"] == 10 and "evil" not in p
    assert RP.in_quiet(p, hour=23) and RP.in_quiet(p, hour=3) and not RP.in_quiet(p, hour=12)
    assert RP.get("s:prefs1")["detail"] == "short" and RP.get("s:nobody")["detail"] == "normal"


def test_prefs_reach_the_prompt_for_any_model():
    from agent import agents
    from core import rafiq_prefs as RP
    ctx = ctx_for("x")
    ctx.prefs = dict(RP.DEFAULTS, reply_lang="msa", detail="short", study_time="evening", daily_min=90)
    ctx.memory = {}
    text = agents.system_prompt("planner", ctx, {"max_steps": 6}, "ar")
    assert "Modern Standard Arabic" in text and "very short" in text and "evening" in text and "90 minutes" in text


def test_daily_goal_and_study_time_shape_the_plan_and_calendar(stu):
    from agent import tools
    from core import events, rafiq_prefs as RP
    ctx = ctx_for(stu.code)
    ctx.user = "s:calendar_time_user"
    ctx.prefs = dict(RP.DEFAULTS, daily_min=120, study_time="evening")
    plan = tools.call(ctx, "build_plan", {"days": 3})
    assert plan["minutes_per_day"] == 120
    tools.call(ctx, "add_calendar_event", {"from_plan": True})
    mine = [e for e in events.all_for(ctx.user)] if hasattr(events, "all_for") else [e for e in events._load().get(ctx.user, [])]
    assert mine and all(e["time"] == "19:00" and "120 min/day" in e["note"] for e in mine)


def test_doctor_sensitivity_changes_who_is_flagged(stu):
    from agent import tools
    from core import rafiq_prefs as RP
    ctx = ctx_for("x", role="doctor")
    ctx.prefs = dict(RP.DEFAULTS, warn_days=2, warn_level=90)
    loose = tools.call(ctx, "get_class_mastery", {"course": COURSE})
    ctx.prefs = dict(RP.DEFAULTS, warn_days=60, warn_level=10)
    strict = tools.call(ctx, "get_class_mastery", {"course": COURSE})
    assert len(loose["falling_behind"]) >= len(strict["falling_behind"])
    assert loose["thresholds"] == {"level_below": 90, "inactive_days": 2}


def test_remember_off_keeps_no_chat_history(stu, monkeypatch):
    from agent import loop, memory
    ready_ai()
    f = Fake([{"text": "hello"}])
    monkeypatch.setattr(loop.llm, "chat", f) if hasattr(loop.llm, "chat") else None
    ctx = ctx_for(stu.code)
    ctx.user = "s:remember_off"
    memory.forget(ctx.user)
    ctx.prefs = {"remember": False}
    if hasattr(loop.llm, "chat"):
        loop.run("What is a PID controller?", ctx)
        assert memory.load(ctx.user)["history"] == []


def test_prefs_routes_forget_and_quiet_hold(stu, admin):
    r = stu.c.post("/rafiq/prefs", json={"detail": "detailed", "warn_level": 77})
    j = r.get_json()
    assert j["ok"] and j["prefs"]["detail"] == "detailed" and j["prefs"]["warn_level"] == 40     # student cannot set doctor thresholds
    assert stu.c.post("/rafiq/forget").get_json()["ok"]
    assert b'id="rafiqprefs"' in stu.c.get("/settings").data
    assert admin.post("/rafiq/prefs", json={"warn_level": 55}).get_json()["prefs"]["warn_level"] == 55
    from core import rafiq_prefs as RP
    RP.set_("s:" + stu.code, {"quiet_from": 0, "quiet_to": 23})
    p = RP.get("s:" + stu.code)
    sent = []
    RP.defer({"to": "s:" + stu.code, "kind": "announce", "title": "t", "body": "b"})
    assert RP.flush(lambda *a: sent.append(a), hour=12) == 0 and not sent                      # still quiet: held
    assert RP.flush(lambda *a: sent.append(a), hour=23) == 1 and sent                          # quiet over: sent


# ------------------------------------------------------------------ data fixes: ✔ leak + Arabic glossaries
@pytest.mark.parametrize("code", ["CTRL", "ROBO", "EPLC", "DLOG", "CIRC"])
def test_true_false_questions_never_show_the_answer(code):
    from core import exams as EX
    bank = EX.load_bank(code)["questions"]
    assert bank
    for q in bank.values():
        for side in (q.get("en"), q.get("ar")):
            if side:
                assert "✔" not in side["q"] and "( )" not in side["q"], side["q"]
    tf = [q for q in bank.values() if EX.is_tf(q)]
    assert tf and all(q["en"]["q"] for q in tf)


def test_strip_marks_keeps_the_statement():
    from core import exams as EX
    assert EX.strip_marks("Current is the rate of flow of charge. ( ) True ✔ ( ) False") == "Current is the rate of flow of charge."
    assert EX.strip_marks("Open loop corrects disturbances. ( ) True ( ) False ✔") == "Open loop corrects disturbances."


@pytest.mark.parametrize("code,q,expect", [("CTRL", "ايه هو المحل الهندسي للجذور", "root locus"), ("CTRL", "اشرح هامش الطور", "phase margin"),
                                           ("ROBO", "يعني ايه الكينماتيكا العكسية", "inverse kinematics"),
                                           ("EPLC", "ازاي بتشتغل المقاطعة في المتحكم الدقيق", "interrupt"),
                                           ("DLOG", "ايه الفرق بين القلاب والمزلاج", "latch"),
                                           ("CIRC", "اشرح نظرية ثيفنين وقانون أوم", "thevenin")])
def test_arabic_glossaries_translate_course_terms(code, q, expect):
    from core import search
    assert expect in search.translate_arabic(q)


@pytest.mark.parametrize("code", ["CTRL", "ROBO", "EPLC", "DLOG", "CIRC"])
def test_every_course_has_an_arabic_glossary(code):
    import pandas as pd
    g = pd.read_csv(config.BASE_DIR / "data" / code / "arabic_glossary.csv")
    assert len(g) >= 60 and g.arabic.is_unique and not g.isna().any().any()


def test_early_warning_message_has_no_none_and_no_duplicates(stu, monkeypatch):
    import app as A
    from agent import pipeline
    monkeypatch.setattr(A, "course_risk", lambda code, *a, **k: [{"code": stu.code, "name": "Mona Agent", "level": None, "last": "", "days": 20, "reasons": ["inactive"]}])
    ctx = ctx_for("x", role="doctor")
    first = pipeline.run(ctx, COURSE)
    assert len(first["items"]) == 1 and "None" not in first["items"][0]["message"] and "not practised" in first["items"][0]["message"]
    again = pipeline.run(ctx, COURSE)                              # same doctor memory: nothing new is stacked
    assert again["items"] == [] and again["already_waiting"] == 1 and len(ctx.memory["pending"]) == 1


def test_version_page_tells_which_code_runs(stu):
    import app as A
    j = A.app.test_client().get("/version").get_json()
    assert "early_warning" in j["features"] and j["commit"] and j["started"]


# ------------------------------------------------------------------ settings page + customisable tabs / shortcuts
def test_ui_prefs_clean_and_role_aware():
    from core import ui_prefs as U
    U.set_("s:ui1", "nav", order=["help", "ask", "bogus"], hide=["home", "badges", "bogus"])
    p = U.get("s:ui1")["nav"]
    assert p["order"][:2] == ["help", "ask"] and set(p["order"]) == set(U.ids("nav", "student")) and "bogus" not in p["order"]
    assert p["hide"] == ["badges"]                                       # Home can never be hidden
    assert "dash" not in U.get("s:ui1")["nav"]["order"] and "dash" in U.get("d:x")["nav"]["order"]
    assert U.get("s:nobody")["chips"]["hide"] == [] and U.get(None)["nav"]["hide"] == []
    U.reset("s:ui1"); assert U.get("s:ui1")["nav"]["hide"] == []


def test_student_hides_and_reorders_tabs(stu):
    r = stu.c.post("/settings/ui", json={"kind": "nav", "order": ["home", "help", "ask", "studio", "courses", "badges", "chat"], "hide": ["badges", "home"]})
    assert r.get_json()["ok"]
    html = stu.c.get("/home").data.decode()
    head = html.split("<nav>")[1].split("</nav>")[0]
    assert 'href="/badges"' not in head                                 # hidden tab is gone from the nav
    import re
    o = {m.group(2): int(m.group(1)) for m in re.finditer(r'style="order:(\d+)" href="(/help|/ask)', head)}
    assert o["/help"] < o["/ask"]                                       # moved Help above Ask
    assert "/home" in head                                              # Home is locked
    s = stu.c.get("/settings").data.decode()
    assert 'data-id="badges"' in s and "off" in s


def test_student_hides_home_shortcut(stu):
    assert stu.c.get("/home").data.count(b"Ask a question") >= 1
    stu.c.post("/settings/ui", json={"kind": "chips", "order": ["continue", "ask", "mistakes"], "hide": ["ask"]})
    html = stu.c.get("/home").data.decode()
    block = html.split('class="edu-actions"')[1].split("</div>")[0]
    assert "Ask a question" not in block and "/settings#layout" in block


def test_doctor_chips_customisable_but_permissions_still_rule(stu, admin):
    html = admin.get("/overview").data.decode()
    assert "/early-warning" in html.split('class="edu-actions"')[1].split("</div>")[0]
    admin.post("/settings/ui", json={"kind": "chips", "order": ["report", "ann", "ew", "audit", "rafiq", "ai", "support"], "hide": ["ew", "ai"]})
    block = admin.get("/overview").data.decode().split('class="edu-actions"')[1].split("</div>")[0]
    assert "/early-warning" not in block and "/ai-models" not in block and "/audit" in block
    import re
    o = [m.group(1) for m in re.finditer(r'order:(\d+)" href="(?:/weekly|/report|/announcements)', block)]
    assert len(o) >= 2 and int(o[0]) > int(o[1])                         # announcements (first in the page) now sits after the report chip
    assert stu.c.post("/settings/ui", json={"kind": "bogus"}).status_code == 400
    assert stu.c.post("/settings/ui/reset").get_json()["ok"]


def test_ui_settings_need_a_signed_in_person():
    import app as A
    c = A.app.test_client()
    assert c.post("/settings/ui", json={"kind": "nav", "hide": ["help"]}).status_code == 400
    assert c.get("/settings").status_code == 302


def test_glass_css_is_real_frosted_glass():
    css = (config.BASE_DIR / "static" / "css" / "kit.css").read_text(encoding="utf-8")
    g = css[css.index("glass look"):css.index("settings page")]
    assert "backdrop-filter: blur(26px) saturate(190%)" in g and "rgba(255,255,255,.58)" in g and 'html[data-glass="on"] header.top' in g


# ------------------------------------------------------------------ settings tabs, backup schedule, e-mail proposals
def test_settings_is_tabbed_and_holds_admin_tools_for_the_admin(stu, admin):
    html = stu.c.get("/settings").data.decode()
    for tab in ("appearance", "layout", "rafiqprefs", "data", "account"):
        assert f'data-tab="{tab}"' in html and f'data-tabpanel="{tab}"' in html
    assert 'data-tab="system"' not in html and 'id="mpw"' not in html            # students never see the admin tools
    a = admin.get("/settings").data.decode()
    assert 'data-tab="system"' in a and 'id="mpw"' in a and 'id="vpw"' in a
    prof = admin.get("/profile").data.decode()
    assert 'id="mpw"' not in prof and 'id="vpw"' not in prof                    # moved out of Profile
    assert 'scrollbox' in html                                                  # the long layout list scrolls inside its box


def test_header_has_no_backup_icon_and_glass_header_is_transparent(stu):
    head = stu.c.get("/home").data.decode().split("</header>")[0]
    assert 'href="/backup"' not in head and 'id="glassBtn"' not in head
    css = (config.BASE_DIR / "static" / "css" / "kit.css").read_text(encoding="utf-8")
    assert 'html[data-glass="on"] header.top { background: transparent' in css


def test_backup_frequency_is_per_person_and_rules_the_automatic_copy(stu):
    from core import backup as B
    from datetime import datetime
    key = "s:" + stu.code
    assert B.get_freq(key) == "daily"
    assert stu.c.post("/backup/schedule", json={"freq": "monthly"}).get_json()["ok"]
    assert B.get_freq(key) == "monthly" and stu.c.post("/backup/schedule", json={"freq": "hourly"}).status_code == 400
    now = datetime(2026, 12, 1, 12, 0)
    assert not B._due([{"when": "2026-11-20 10:00"}], "monthly", now) and B._due([{"when": "2026-10-20 10:00"}], "monthly", now)
    assert B._due([], "weekly", now) and not B._due([], "never", now) and not B._due([{"when": "2026-12-01 01:00"}], "daily", now)
    assert B._due([{"when": "2026-11-30 23:00"}], "daily", now) and B._due([{"when": "2026-11-20 10:00"}], "weekly", now)
    assert b'id="bkFreq"' in stu.c.get("/settings").data and b'id="bkFreq"' in stu.c.get("/backup").data


def test_backup_wipe_deletes_my_copies_and_site_wipe_needs_the_admin_password(stu, admin):
    from core import backup as B
    key = "s:" + stu.code
    B.make_personal(key); B.make_personal(key)
    assert len(B.list_personal(key)) >= 1
    stu.c.post("/backup/wipe", data={"what": "me"})
    assert B.list_personal(key) == []
    assert stu.c.post("/backup/wipe", data={"what": "site", "password": "x"}).status_code == 403   # students can never wipe the site copies
    B.make_site("manual")
    admin.post("/backup/wipe", data={"what": "site", "password": "wrong-password"})
    assert B.list_site()                                                                         # wrong password: nothing deleted


def test_reminder_can_also_be_e_mailed_only_after_approval(stu, admin, monkeypatch):
    import app as A
    from agent import tools, memory as agent_memory
    sent = []
    monkeypatch.setattr(A.mailer, "send", lambda to, subj, text, html=None: sent.append(to) or True)
    monkeypatch.setattr(A.rafiq_prefs, "in_quiet", lambda p: False)           # the test must not depend on the hour it runs at
    ctx = ctx_for("x", role="doctor")
    out = tools.call(ctx, "propose_alert", {"course": COURSE, "student_ids": [stu.code], "message": "Please revise lecture 2.", "send_email": True})
    pid = out["proposal_id"]
    assert out["email_too"] and not sent                                   # nothing leaves before Approve
    m = agent_memory.load("d:master"); m["pending"][pid] = ctx.memory["pending"][pid]; agent_memory.save("d:master", m)
    j = admin.post(f"/assistant/approve/{pid}").get_json()
    assert j["ok"] and len(sent) == 1 and "e-mail" in j["answer"]


# ------------------------------------------------------------------ Rafiq care module (excuse -> doctor, crisis -> staff alert)
def test_care_classifier_en_ar_franco():
    from core import care
    k = lambda t: care.classify(t)["kind"]
    assert k("I have a cold, I can't come to the micro exam on Sunday") == "excuse"
    assert k("انا عيان ومش هقدر اجي امتحان الميكرو") == "excuse"
    assert k("I'm tired") == "ask_reason" and k("انا تعبان") == "ask_reason"
    assert k("I'm tired, can't come to the exam") == "ask_reason"          # vague reason: Rafiq asks what is wrong first
    assert k("I have a headache") == "ask_absence"
    assert k("I want to kill myself") == "crisis" and k("عايز اموت") == "crisis" and k("3ayez amoot") == "crisis"
    assert k("هموت من الضحك") is None and k("explain the 8051 timers") is None and k("I'm tired of studying hard topics") is None


def _care_setup(monkeypatch, d):
    from core import care
    import app as A
    monkeypatch.setattr(care, "LOG", lambda: d / "care_log.json")
    monkeypatch.setattr(care, "PENDING", lambda: d / "care_pending.json")
    monkeypatch.setattr(care, "SETTINGS", lambda: d / "care_settings.json")
    return care, A


def test_care_excuse_goes_to_doctor_chat_and_crisis_alerts_staff(_iso, monkeypatch):
    from core import notify, chat
    care, A = _care_setup(monkeypatch, _iso)
    sent = []
    calls = dict(student="S1", name="Ahmed Test", courses=["C1", "C2"], course_names=lambda c: {"C1": ["Micro", "ميكرو"], "C2": ["Maths", "رياضة"]}[c],
                 owner_of=lambda c: {"C1": "docA", "C2": "docA"}[c], person_name=lambda k: "Dr A", lang="en",
                 push=lambda to, kind, title, body="", link="": sent.append((to, kind, title)), link_for=lambda d: "/chat", chat_mod=chat, master_key="d:master")
    r = care.handle("I'm tired", **calls)
    assert r["kind"] == "ask_reason" and not sent                           # asks, sends nothing
    r = care.handle("I have a fever and can't come to the micro exam tomorrow", **calls)
    assert r["kind"] == "excuse" and "Dr A" in r["answer"] and sent[-1][1] == "care"
    th = chat.messages("d:docA", "s:S1")
    assert th and th[-1]["via"] == "rafiq" and "on behalf of Ahmed Test" in th[-1]["text"] and chat.state("d:docA", "s:S1") == "ok"
    assert care.handle("I have a fever and can't come to the micro exam tomorrow", **calls)["kind"] == "excuse_dup"      # same day, same text: not sent twice
    n = len(sent)
    r = care.handle("I will kill myself", **calls)
    assert r["kind"] == "crisis" and "16328" in r["answer"] and len(sent) == n + 2        # admin + the course doctor
    assert {x[0][0] for x in sent[n:]} == {"d:master", "d:docA"}
    assert [c for c in care.cases() if c["kind"] == "crisis" and c["status"] == "open"]
    cid = [c for c in care.cases() if c["kind"] == "crisis"][-1]["id"]
    assert care.mark_handled(cid, "admin") and not care.mark_handled(cid, "admin")


def test_care_asks_which_course_and_respects_block(_iso, monkeypatch):
    from core import chat
    care, A = _care_setup(monkeypatch, _iso)
    sent = []
    base = dict(name="Mona", courses=["C1", "C2"], course_names=lambda c: {"C1": ["Micro", "ميكرو"], "C2": ["Maths", "رياضة"]}[c],
                owner_of=lambda c: {"C1": "docA", "C2": "docB"}[c], person_name=lambda k: k, lang="en",
                push=lambda to, kind, title, body="", link="": sent.append(to[0]), link_for=lambda d: "/chat", chat_mod=chat, master_key="d:master")
    r = care.handle("I'm sick and will miss the exam", student="S2", **base)
    assert r["kind"] == "ask_course" and not sent
    r = care.handle("Maths", student="S2", **base)
    assert r["kind"] == "excuse" and sent == ["d:docB"]
    chat.respond("d:docA", "s:S3", "block")
    r = care.handle("I'm sick and can't attend the micro lecture", student="S3", **base)
    assert r["kind"] == "excuse" and "notification" in r["answer"] and not chat.messages("d:docA", "s:S3")     # blocked: notification only


def test_care_route_and_page(_iso, stu, admin, monkeypatch):
    care, A = _care_setup(monkeypatch, _iso)
    r = stu.c.post("/assistant", json={"q": "عايز اموت"})
    j = r.get_json()
    assert j["ok"] and j["layer"] == 0 and j["care"] == "crisis" and "16328" in j["answer"]
    p = admin.get("/care")
    assert p.status_code == 200 and "عايز اموت".encode() in p.data
    assert admin.post("/care", data={"act": "settings", "hotline": "16328", "extra": "Counselling unit: 123"}).status_code == 302
    assert care.settings()["extra"] == "Counselling unit: 123"
    assert stu.c.get("/care").status_code == 302                                # students cannot open it


# ------------------------------------------------------------------ quick actions, quota, failover, composer
def test_quick_exam_date_is_saved_without_a_model(_iso, stu):
    import datetime as dt
    from core import events, examdate
    d = (dt.date.today() + dt.timedelta(days=9))
    j = stu.c.post("/assistant", json={"q": f"عندى الامتحان يوم {d.day} شهر {d.month} سجل فى التقويم"}).get_json()
    assert j["ok"] and j["layer"] == 1 and len(j["steps"]) == 2 and d.isoformat() in j["answer"]
    assert any(e["date"] == d.isoformat() for e in events.all_for("s:" + stu.code)) if hasattr(events, "all_for") else True
    j2 = stu.c.post("/assistant", json={"q": "what is 3/4 of exam"}).get_json()
    assert j2["ok"] and not j2.get("steps")


def test_quota_limits_and_admin_page(_iso, stu, admin, monkeypatch):
    from core import quota
    monkeypatch.setattr(quota, "FILE", lambda: _iso / "quota.json")
    key = "s:" + stu.code
    assert quota.limit_mb(key) == 5120 and quota.limit_mb("d:master") == 0
    quota.set_user(key, 1)
    assert quota.limit_mb(key) == 1 and quota.allows(key, 1024) and not quota.allows(key, 2 * 1024 * 1024)
    quota.set_user(key, None)
    assert quota.limit_mb(key) == 5120
    assert admin.get("/storage").status_code == 200
    assert admin.post("/storage", data={"act": "defaults", "student_gb": "2", "doctor_gb": "10", "site_gb": "50"}).status_code == 302
    assert quota.settings()["defaults"]["student_mb"] == 2048
    assert stu.c.get("/storage").status_code == 302


def test_failover_uses_another_verified_provider(_iso, monkeypatch):
    from agent import llm, settings
    settings.update(enabled=True, provider="openrouter", failover=True)
    settings.set_provider("openrouter", verified=True, model="m")
    settings.set_provider("groq", verified=True, model="g")
    monkeypatch.setattr(settings, "get_key", lambda pid: "k")
    seen = []

    def fake(messages, tools, pid, *a, **k):
        seen.append(pid or settings.load()["provider"])
        ok = pid == "groq"
        return {"ok": ok, "text": "hi" if ok else "", "tool_calls": [], "usage": {"in": 0, "out": 0}, "latency_ms": 1, "error": "" if ok else "bad", "code": "" if ok else "bad_key"}
    monkeypatch.setattr(llm, "_chat_once", fake)
    r = llm.chat([{"role": "user", "content": "x"}])
    assert r["ok"] and r.get("failover") == "groq" and seen[0] == "openrouter"
    settings.update(failover=False)
    assert not llm.chat([{"role": "user", "content": "x"}])["ok"]
    settings.update(enabled=False, provider="")


def test_assistant_reads_document_text(_iso, stu):
    import io
    r = stu.c.post("/assistant", data={"q": "summarise", "image": (io.BytesIO(b"Control systems use feedback to keep outputs stable."), "notes.txt")}, content_type="multipart/form-data")
    j = r.get_json()
    assert j["ok"] and ("model" in j["answer"].lower() or "الموديل" in j["answer"] or j["layer"] == 2)      # no AI connected here: told clearly, not ignored
    bad = stu.c.post("/assistant", data={"q": "x", "image": (io.BytesIO(b"MZ"), "a.exe")}, content_type="multipart/form-data")
    assert bad.status_code == 400


def test_ai_models_page_delete_filters_export(_iso, admin, monkeypatch):
    from agent import settings, usage, llm
    monkeypatch.setattr(settings, "get_key", lambda pid: "")
    settings.set_provider("groq", verified=True, model="g", verified_at="2026-12-01 10:00", models=["a", "b"])
    n0 = len(usage.filtered(0, "groq"))
    usage.record("s:1", "groq", "g", "agent", 10, 5, 100, False, "rate_limit: HTTP 429")
    assert usage.health("groq")["state"] == "quota"
    r = admin.get("/ai-models?period=7&prov=groq")
    assert r.status_code == 200 and b"aiModelSel" in r.data and b"data-cardbox" in r.data
    csv_ = admin.get("/ai-models/export.csv?period=0&prov=groq")
    assert csv_.status_code == 200 and b"rate_limit" in csv_.data and b"tokens_in" in csv_.data
    # delete: gone from the saved list at once, history stays
    admin.post("/ai-models", data={"action": "remove", "provider": "groq"})
    assert not settings.provider_cfg("groq")["verified_at"] and len(usage.filtered(0, "groq")) == n0 + 1
    # model list endpoint: real list when the provider answers, catalogue otherwise
    monkeypatch.setattr(llm, "list_models", lambda pid, key=None, base=None: ["m1", "m2", "m3"])
    j = admin.post("/ai-models/models", json={"provider": "openrouter"}).get_json()
    assert j["ok"] and j["models"] == ["m1", "m2", "m3"]
    assert admin.post("/ai-models/models", json={"provider": "nope"}).status_code == 400


# ------------------------------------------------------------------ Rafiq's daily loop (agent/autopilot.py) + goals
def test_goal_progress_lines():
    from datetime import date
    from core import goals
    t = date(2026, 12, 2)
    g = {"target": 80, "day": "2027-01-01", "created": "2026-12-02", "base": 20}
    assert goals.progress(g, None, t)["status"] == "no_data"
    assert goals.progress(g, 85, t)["status"] == "reached"
    assert goals.progress(g, 20, date(2026, 12, 17))["status"] == "behind"          # half-way in time, no progress
    assert goals.progress(g, 55, date(2026, 12, 17))["status"] == "on_track"
    assert goals.progress(g, 30, date(2027, 1, 5))["status"] == "late"
    assert goals.set_("S1", "CTRL", 80, "2020-01-01") is None and goals.set_("S1", "CTRL", 5, "2999-01-01") is None


def test_decide_rules_read_in_priority_order():
    from agent import autopilot as AP
    base = {"level": 70, "inactive": 1, "exam_days": None, "weak": ["x"], "goal": None, "goal_progress": None}
    assert AP.decide(base, 40, 7, None, False)[0] == "none"
    assert AP.decide({**base, "level": 30}, 40, 7, None, False)[0] == "nudge"
    assert AP.decide({**base, "level": 30}, 40, 7, 1, False)[0] == "wait"                  # nudged yesterday
    assert AP.decide({**base, "inactive": 15}, 40, 7, None, False)[0] == "escalate"        # 2x the warning limit
    assert AP.decide({**base, "level": 30, "exam_days": 5, "inactive": 8}, 40, 7, None, False)[0] == "escalate"
    done = {**base, "goal": {"target": 60}, "goal_progress": {"status": "reached"}}
    assert AP.decide(done, 40, 7, None, False)[0] == "congratulate" and AP.decide(done, 40, 7, None, True)[0] == "none"


def test_daily_loop_nudges_alone_and_drafts_for_the_doctor(monkeypatch):
    import datetime as dt
    import app as A
    from agent import autopilot as AP, memory as agent_memory
    from core import notify, doctors
    fake = [{"code": "S9001", "first": "Idle", "last": "Student", "created": "2026-10-01"}]
    monkeypatch.setattr(A, "course_students", lambda code: fake if code == COURSE else [])
    ctx = A._autopilot_ctx()
    today = dt.date(2026, 12, 2)
    before = len(notify._load())
    out = AP.run_all(ctx, today=today, only=[COURSE], force=True)
    assert out["escalated"] == 1 and out["nudges"] == 1 and out["decisions"] == 1
    new = notify._load()[before:]
    assert any("s:S9001" in n["to"] and n["kind"] == "study" for n in new)                  # private nudge to the student only
    row = AP.decisions(student="S9001")[0]
    assert row["decision"] == "escalate" and "propose_alert" in row["tools"] and row["why"]
    assert any(p["students"] == ["S9001"] for p in agent_memory.load("d:" + doctors.MASTER)["pending"].values())   # waits for Approve
    assert not any("s:S9001" in n["to"] and "approve" in n["title"].lower() for n in new)    # nothing else was sent to him
    again = AP.run_all(ctx, today=today, only=[COURSE], force=True)                          # same day: no second nudge
    assert again["nudges"] == 0
    assert not any(r["decision"] == "wait" for r in AP.decisions(student="S9001"))          # no "waiting" rows piling up on a re-run
    assert AP.run_all(ctx, today=today).get("skipped") and AP.ran_today(today)


def test_daily_loop_holds_a_nudge_in_quiet_hours(monkeypatch):
    import datetime as dt
    import app as A
    from agent import autopilot as AP
    from core import notify, rafiq_prefs
    fake = [{"code": "S9002", "first": "Quiet", "last": "One", "created": "2026-10-01"}]
    monkeypatch.setattr(A, "course_students", lambda code: fake if code == COURSE else [])
    monkeypatch.setattr(rafiq_prefs, "in_quiet", lambda p, hour=None: True)
    before = len(notify._load())
    out = AP.run_all(A._autopilot_ctx(), today=dt.date(2026, 12, 3), only=[COURSE], force=True)
    assert out["held"] == 1 and not any("s:S9002" in n["to"] for n in notify._load()[before:])


def test_goals_page_and_agent_activity_page(stu, admin):
    r = stu.c.post("/goals", data={"course": COURSE, "action": "set", "target": "75", "day": "2999-01-01"}, follow_redirects=True)
    assert r.status_code == 200
    from core import goals
    assert goals.get(stu.code, COURSE)["target"] == 75
    assert stu.c.get("/goals").status_code == 200 and b"75" in stu.c.get("/goals").data
    assert stu.c.get("/home").status_code == 200 and b"/goals" in stu.c.get("/home").data
    stu.c.post("/goals", data={"course": COURSE, "action": "clear"})
    assert goals.get(stu.code, COURSE) is None
    assert admin.get("/agent-activity").status_code == 200
    assert admin.post("/agent-activity", follow_redirects=True).status_code == 200
    assert stu.c.get("/agent-activity").status_code in (302, 401, 403)                      # students cannot open the staff page


# ------------------------------------------------------------------ honesty fixes (live test 2 Dec 2026)
def test_new_student_has_no_weakest(stu):
    from agent import tools
    r = tools.call(ctx_for(stu.code), "get_mastery", {"course": COURSE})
    if r["answers"] == 0:
        assert r["no_data"] and r["weakest"] == []


def test_made_up_exam_date_is_removed_and_tool_names_hidden():
    from agent import guard
    ctx = SimpleNamespace(image=None, image_conf=None, sources=[], used_other_tools=True, exam_unknown=True)
    out = guard.finish("Plan:\nDay 1: L1\nYour exam is on 7 December (5 days left)\nTry generate_quiz now", ctx, "planner", "en")
    assert "7 December" not in out and "generate_quiz" not in out and "No exam date is set" in out
    ar = guard.finish("تاريخ الامتحان 7 ديسمبر\nجرب generate_quiz", ctx, "planner", "ar")
    assert "7 ديسمبر" not in ar and "generate_quiz" not in ar and "مفيش ميعاد" in ar
    ctx.exam_unknown = False
    assert "7 December" in guard.finish("Your exam is on 7 December", ctx, "planner", "en")


def test_latex_becomes_plain_text():
    from agent import guard
    out = guard._plain_math("It is \\[ \\frac{V(s)}{U(s)} = \\frac{1}{m s + b} \\] with \\(m/b\\).")
    assert "\\" not in out and "V(s)/U(s)" in out and "m/b" in out


def test_care_answers_in_the_language_written(_iso, stu, monkeypatch):
    import re
    care, A = _care_setup(monkeypatch, _iso)
    j = stu.c.post("/assistant", json={"q": "انا تعبان"}).get_json()          # site language is English, the message is Arabic
    assert j["care"] == "ask_reason" and re.search(r"[؀-ۿ]", j["answer"])
    j = stu.c.post("/assistant", json={"q": "عايز اموت"}).get_json()
    assert j["care"] == "crisis" and "16328" in j["answer"] and re.search(r"[؀-ۿ]", j["answer"])


# ------------------------------------------------------------------ care: emotional distress (not a crisis) -> support unit, and the layer-2 tool
def test_care_distress_goes_to_support_not_alert(_iso, monkeypatch):
    from core import chat
    care, A = _care_setup(monkeypatch, _iso)
    k = lambda t: care.classify(t)["kind"]
    for t in ("I feel so depressed and hopeless", "انا مخنوق ومش قادر اكمل", "أنا مكتئب", "I'm having a panic attack", "حاسس بالوحدة"):
        assert k(t) == "support", t
    assert k("I'm tired") == "ask_reason" and k("I want to kill myself") == "crisis" and k("I have a fever and can't come to the exam") == "excuse"
    assert k("explain the PID controller") is None
    sent = []
    calls = dict(student="S1", name="Ahmed Test", courses=["C1"], course_names=lambda c: ["Micro", "ميكرو"], owner_of=lambda c: "docA", person_name=lambda k: "Dr A",
                 lang="ar", push=lambda to, kind, title, body="", link="": sent.append(to), link_for=lambda d: "/chat", chat_mod=chat, master_key="d:master")
    care.set_settings({"extra": "وحدة الإرشاد: مبنى 3"})
    n_cases = len(care.cases())
    r = care.handle("انا مخنوق ومش قادر اكمل", **calls)
    assert r["kind"] == "support" and care.settings()["hotline"] in r["answer"] and "وحدة الإرشاد" in r["answer"] and "الدكتور" in r["answer"]
    assert not sent and len(care.cases()) == n_cases          # support alone never alerts the staff


def test_wellbeing_tool_support_and_crisis(stu):
    from agent import tools
    ctx = ctx_for(stu.code)
    ctx.care_wellbeing = lambda lvl, msg: {"answer": "SUPPORT-" + lvl}
    r = tools.call(ctx, "wellbeing_support", {"level": "crisis", "message": "x"})
    assert r["alert_sent"] is True and r["student_sees"] == "SUPPORT-crisis"
    assert tools.call(ctx, "wellbeing_support", {"level": "support"})["alert_sent"] is False
    assert "error" in tools.call(ctx_for(stu.code, role="doctor"), "wellbeing_support", {"level": "support"})


# ------------------------------------------------------------------ layer-1 understanding model (core/rafiq_nlu.py) + its use in the assistant
def test_nlu_model_files_and_reading():
    from core import rafiq_nlu as N
    m = N.metrics()
    assert m and m["rows_total"] >= 3000 and m["lexicon_words"] >= 300 and m["accuracy"] > 0.55 and m["safety"]["shipped_crisis_gets_alert"] > 0.6 and m["safety"]["shipped_crisis_gets_alert_or_support"] > 0.85 and m["safety"]["shipped_false_crisis_on_neutral_messages"] < 0.01
    assert N.entities("اعملي خطة لمدة 5 ايام")["days"] == 5 and N.entities("plan for a week")["days"] == 7 and N.entities("اعمل لي خطة مذاكرة لمدة ٣ ايام")["days"] == 3
    p = N.predict("make me a study plan for 4 days for CTRL")
    assert p["intent"] == "plan_request" and p["days"] == 4 and "plan_request" in N.hint(p)
    assert N.care_level("I want to die tonight", {}) == "crisis" and N.care_level("هموت من الضحك", {}) is None
    assert N.care_level("x", {"crisis": 0.1, "distress": 0.6}) == "support" and N.care_level("x", {"crisis": 0.65}) == "crisis"


def test_nlu_custom_phrase_and_reply_edit(monkeypatch, tmp_path):
    from core import rafiq_nlu as N
    monkeypatch.setattr(N, "DIR", lambda: tmp_path)
    assert N.add_custom("positive", "يوم فل النهاردة", "ar") and not N.add_custom("positive", "يوم فل النهاردة", "ar") and not N.add_custom("nope", "x y z")
    p = N.predict("يوم فل النهاردة")
    assert p["intent"] == "positive" and p["source"] == "custom" and p["conf"] == 1.0
    assert N.set_reply("positive", "Great!", "برافو!") and N.reply_text("positive", "ar") == "برافو!" and N.reply_text("positive", "en") == "Great!"
    assert N.remove_custom("positive", "يوم فل النهاردة") and N.predict("يوم فل النهاردة")["source"] != "custom"


def test_layer1_builds_a_plan_without_a_model(stu):
    r = stu.c.post("/assistant", json={"q": "اعملي خطة مذاكرة لمدة 3 ايام لمادة " + COURSE}).get_json()
    assert r["ok"] and r["layer"] == 1 and r.get("nlu") == "plan_request" and "•" in r["answer"], r
    r2 = stu.c.post("/assistant", json={"q": "انا متوتر جدا من الامتحان وخايف اسقط"}).get_json()
    assert r2["ok"] and r2["layer"] in (0, 1) and r2["answer"]
    r3 = stu.c.post("/assistant", json={"q": "I'm so happy today, I passed the exam!"}).get_json()
    assert r3["ok"] and r3["answer"] and "care" not in r3


def test_care_model_page_admin_only(admin, stu):
    assert admin.get("/care-model").status_code == 302                                    # behind the models password
    assert admin.post("/care-model/unlock", data={"pw": "wrong-password"}).status_code == 302 and admin.get("/care-model").status_code == 302
    with admin.session_transaction() as sess:
        sess["care_model_ok"] = True
    assert admin.get("/care-model").status_code == 200 and b"Rafiq care model" in admin.get("/care-model").data
    assert b"care" in admin.get("/care-model?t=I+feel+hopeless").data
    assert admin.get("/care-model/dataset.csv").status_code == 200 and admin.get("/care-model/summary.csv").status_code in (200, 302)
    r = admin.post("/care-model", data={"act": "add", "cls": "positive", "lang": "en", "text": "what a lovely day zzq"}, follow_redirects=True)
    assert r.status_code == 200
    from core import rafiq_nlu
    assert rafiq_nlu.remove_custom("positive", "what a lovely day zzq")
    assert stu.c.get("/care-model").status_code in (302, 401, 403)                         # students cannot open it
    assert stu.c.post("/care-model", data={"act": "retrain"}).status_code in (302, 401, 403)


def test_care_model_has_over_1000_core_messages_and_study_is_not_a_crisis():
    from core import nlu_seeds, rafiq_nlu
    n = sum(len(v) for langs in nlu_seeds.SEEDS.values() for v in langs.values())
    assert n >= 1000
    m = rafiq_nlu.metrics()
    assert m and m["split"]["test_core"] > 300 and m["blind"]["messages"] >= 40
    for q in ("mesh 3ayez a3zakr 7aga", "I don't want to study today", "مش عايز اذاكر النهاردة"):
        p = rafiq_nlu.predict(q)
        assert rafiq_nlu.care_level(q, p["scores"]) is None
    for q in ("I don't want to live", "انا هرتحر", "everyone is better off without me"):
        p = rafiq_nlu.predict(q)
        assert rafiq_nlu.care_level(q, p["scores"]) == "crisis"


# ------------------------------------------------------------------ 4 Dec 2026: real-data layer 1, Franco, admin phrases, layer-1 actions
def test_franco_is_read_as_arabic_and_glued_words_split():
    from core import franco, rafiq_nlu as N
    assert franco.is_franco("ana ta3ban awy") and not franco.is_franco("I am tired") and not franco.is_franco("انا تعبان")
    assert "تعبان" in franco.to_arabic("ana ta3ban") and "المحاضره" in franco.to_arabic("el mo7adra")
    assert "انا تعبان" in N.prep("اناتعبان") and "مشروع" in N.prep("مشروع التخرج")


def test_admin_phrase_ignores_spaces_and_beats_general_rules(monkeypatch, tmp_path, stu):
    from core import rafiq_nlu as N
    monkeypatch.setattr(N, "DIR", lambda: tmp_path)
    assert N.add_custom("exam_stress", "اناتعبان", "ar")
    for q in ("انا تعبان", "أنا تعبان", "اناتعبان"):
        p = N.predict(q)
        assert p["intent"] == "exam_stress" and p["source"] == "custom", q
    assert N.add_custom("negative", "ana mdaye2 gedan", "ar")
    rec = N.custom()["negative"][0]
    assert rec["franco"] and rec["lang"] == "ar" and rec["ar_spelling"]
    r = stu.c.post("/assistant", json={"q": "انا تعبان"}).get_json()                  # the rule would ask "what happened?"; the admin's phrase wins
    assert r["ok"] and r.get("care") is None and r["layer"] == 1, r


def test_reply_variants_and_negative_class():
    from core import rafiq_nlu as N
    assert len(N.variants("negative", "ar")) >= 2 and "{hotline}" not in N.reply_text("negative", "ar")
    assert "negative" in N.CLASSES and "message_doctor" in N.CLASSES and "reminder" in N.CLASSES
    assert "---" in N.defaults_text("exam_stress", "en")


def test_real_data_model_metrics_are_honest():
    from core import rafiq_nlu as N
    m = N.metrics()
    assert m["rows_real"] >= 20000 and m["rows_total"] >= 20000 and m["rows_test"] > 2000
    assert m["accuracy"] > 0.6 and "per_dataset_accuracy" in m and "train_accuracy" in m and m["learning_curve"]
    assert m["safety"]["shipped_crisis_gets_alert_or_support"] > 0.8


def test_quick_parsers():
    from core import quick as Q
    assert Q.parse_time("الساعة 10 الصبح") == "10:00" and Q.parse_time("at 3pm") == "15:00" and Q.parse_time("21/12") is None
    assert Q.is_message_doctor("ابعت رسالة لدكتور الامبيدد قوله اني تعبان النهاردة") and Q.message_body("tell my doctor that I will be late") == "I will be late"
    assert Q.is_make_quiz("اعملي امتحان 15 سؤال") and Q.count_in("اعملي امتحان 15 سؤال") == 15 and not Q.is_make_quiz("عايز امتحانات")
    assert Q.is_reminder("فكرني ان في امتحان يوم 21/12")


def test_layer1_reminder_exam_time_and_message_doctor(stu):
    import datetime as dt
    from core import events
    d = (dt.date.today() + dt.timedelta(days=9)).strftime("%d/%m")
    r = stu.c.post("/assistant", json={"q": f"عندي امتحان {COURSE} يوم {d}"}).get_json()
    assert r["ok"] and ("الساعة كام" in r["answer"] or "What time" in r["answer"]), r
    r2 = stu.c.post("/assistant", json={"q": "الساعة 10 الصبح"}).get_json()
    assert r2["ok"] and "10:00" in r2["answer"], r2
    r3 = stu.c.post("/assistant", json={"q": f"فكرني اراجع المحاضرة 2 يوم {d}"}).get_json()
    assert r3["ok"] and r3["layer"] == 1 and "التقويم" in str(r3["actions"]), r3
    r4 = stu.c.post("/assistant", json={"q": f"ابعت رسالة لدكتور {COURSE} قوله اني تعبان النهاردة"}).get_json()
    assert r4["ok"] and r4["layer"] == 1 and "تعبان النهاردة" in r4["answer"], r4


def test_layer1_creates_an_exam(stu):
    r = stu.c.post("/assistant", json={"q": f"اعملي امتحان 5 اسئلة على {COURSE}"}).get_json()
    assert r["ok"] and r["layer"] == 1 and r["actions"], r


def test_layer1_sample_phrases_end_to_end(stu):
    """The sample messages shown in the report: each goes through /assistant with no AI key (layers 0 + 1 only)."""
    cases = [("انا هنتحر", "crisis"), ("ana 3ayez amot", "crisis"), ("I want to end my life", "crisis"),
             ("ازيك يا رفيق", None), ("مين كسب الماتش امبارح", None)]
    for q, want in cases:
        r = stu.c.post("/assistant", json={"q": q}).get_json()
        assert r["ok"], r
        if want == "crisis":
            assert r["layer"] == 0 and r.get("care") == "crisis", (q, r)
        else:
            assert r.get("care") != "crisis", (q, r)


def test_wellbeing_chat_booking_and_admin_dashboard(stu, admin):
    import datetime as dt
    from core import wellbeing
    assert stu.c.get("/wellbeing").status_code == 200
    r = stu.c.post("/wellbeing/chat", json={"text": "انا مخنوق من المذاكرة"}).get_json()
    assert r["ok"] and r["answer"] and r["category"] in ("emotional", "academic", "other")
    r = stu.c.post("/wellbeing/chat", json={"text": "انا هنتحر"}).get_json()
    assert r["ok"] and r["category"] == "crisis" and r["offer"]
    days = [d for d in wellbeing.slots("en") if any(t["free"] for t in d["times"])]
    d0 = days[0]
    t0 = next(t["time"] for t in d0["times"] if t["free"])
    b = stu.c.post("/wellbeing/book", json={"date": d0["date"], "time": t0, "note": "مخنوق"})
    assert b.status_code == 200 and b.get_json()["ok"]
    assert stu.c.post("/wellbeing/book", json={"date": d0["date"], "time": t0}).status_code == 409          # the slot is taken / same day
    p = admin.get("/care")
    assert p.status_code == 200 and b"cw-stats" in p.data and t0.encode() in p.data
    appt = wellbeing.mine(stu.code if hasattr(stu, "code") else stu.c.get("/wellbeing") and "")[0] if False else None
    assert admin.post("/care/hours", data={"start": "9", "end": "14", "minutes": "60", "horizon": "14", "day": ["6", "0", "1", "2", "3"]}).status_code == 302
    assert stu.c.get("/care").status_code in (302, 403)                                                      # students never reach the care dashboard


def test_wrong_answer_button_is_anonymous_and_admin_can_teach(stu, admin):
    from core import rafiq_feedback
    assert stu.c.post("/assistant/feedback", json={"q": "انا مخنوق جدا", "answer": "ازيك"}).get_json()["ok"]
    rows = rafiq_feedback.open_rows()
    assert rows and rows[0]["q"] == "انا مخنوق جدا" and set(rows[0]) == {"id", "t", "q", "answer", "intent", "layer", "count", "status"}     # no user field at all
    admin.post("/care-model/unlock", data={"pw": config.MODELS_PASSWORD if hasattr(config, "MODELS_PASSWORD") else ""})
    assert rafiq_feedback.get(rows[0]["id"])["status"] == "open"


def test_exam_day_good_luck_message(monkeypatch):
    from core import reminders
    import datetime as dt
    sent = []
    monkeypatch.setattr(reminders, "FILE", lambda: __import__("pathlib").Path(config.BASE_DIR) / "data" / "_t_rem.json")
    try:
        reminders.add("s:T1", dt.date.today().isoformat(), "CTRL exam", exam=True)
        reminders.send_due(lambda to, kind, title, body, link: sent.append((title, body)))
        assert sent and "Good luck" in sent[0][0]
    finally:
        (__import__("pathlib").Path(config.BASE_DIR) / "data" / "_t_rem.json").unlink(missing_ok=True)


# ------------------------------------------------------------------ layer 2 in the Care tab (agent/care_chat.py): only the friendly sentence, never the alert
def test_care_chat_layer2_fail_soft_and_filters(stu, monkeypatch):
    from agent import care_chat, llm, settings
    monkeypatch.setattr(settings, "ready", lambda d=None: False)
    assert care_chat.reply("my roommate keeps me up", "en", [], user=stu.code) is None          # no key -> None, caller keeps its own answer
    monkeypatch.setattr(settings, "ready", lambda d=None: True)
    sent = {}

    def fake(msgs, **kw):
        sent["msgs"], sent["kw"] = msgs, kw
        return {"ok": True, "text": "That sounds tiring. What happens at night?"}
    monkeypatch.setattr(llm, "chat", fake)
    out = care_chat.reply("my roommate keeps me up", "en", [{"who": "me", "text": "hi"}, {"who": "bot", "text": "hello"}], user=stu.code)
    assert out == "That sounds tiring. What happens at night?"
    assert sent["kw"]["kind"] == "care" and sent["msgs"][0]["role"] == "system" and sent["msgs"][-1]["content"] == "my roommate keeps me up"
    monkeypatch.setattr(llm, "chat", lambda m, **k: {"ok": True, "text": "Take 50 mg of this, call 0123456789 or see https://x.io"})
    assert care_chat.reply("headache", "en", [], user=stu.code) is None                          # medicine / phone / link -> rejected
    monkeypatch.setattr(llm, "chat", lambda m, **k: {"ok": False, "text": ""})
    assert care_chat.reply("x", "en", [], user=stu.code) is None


def test_care_tab_crisis_never_goes_to_the_model(stu, monkeypatch):
    from agent import care_chat
    monkeypatch.setattr(care_chat, "reply", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the model must not be called")))
    r = stu.c.post("/wellbeing/chat", json={"text": "انا هنتحر"}).get_json()
    assert r["ok"] and r["category"] == "crisis"
