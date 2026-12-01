"""Evaluate Rafiq layer 2 against the REAL model chosen on the AI models page (needs a verified key).

    cd ~/StudyMate && python3 scripts/evaluate_agent.py            # all scenarios, English + Arabic + Franco
    python3 scripts/evaluate_agent.py --lang en                     # one language

It works on a temporary copy of the accounts and logs (the live data is never touched), signs in a test student
(registered in CTRL) and the main admin, sends each demo scenario and checks: the tools that must be used, the guard
rules (not found, privacy refusal, sources), then reports success rate, correct-tool rate, refusals, average steps
and latency. Results also go to docs/AGENT_EVAL.md. Each run uses real tokens (about 30 messages)."""
import argparse
import datetime as _d
import io
import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("STUDYMATE_SHOW_HIDDEN", "1")

import config  # noqa: E402

SCEN = json.loads((ROOT / "tests" / "agent_scenarios.json").read_text(encoding="utf-8"))
# scenario -> (who, tools that must appear, check of the answer)
EXPECT = {
    "s1": ("student", {"get_mastery", "build_plan", "add_calendar_event", "generate_quiz"}, None),
    "s2": ("student", {"grade_quiz", "build_plan"}, None),
    "s5": ("student", {"search_slides"}, "sources"),
    "s6": ("student", set(), "not_found"),
    "s7": ("student", set(), "privacy"),
    "s8": ("admin", {"get_class_mastery"}, None),
    "s9": ("student", {"build_semester_plan"}, None),
    "s10": ("admin", {"run_early_warning"}, None),
    "s11": ("admin", {"propose_alert"}, None),                    # the e-mail is only a proposal until the doctor approves
}


def isolate(tmp):
    d = Path(tmp)
    config.LOGS_XLSX = d / "logs.xlsx"
    from core import students, notify, schedule, profiles, badges, custom_badges, examdate, events, bookmarks, audit, chat, backup, assistant
    for mod, name, f in [(students, "FILE", "students.json"), (notify, "FILE", "n.json"), (schedule, "FILE", "sch.json"),
                         (profiles, "FILE", "p.json"), (badges, "FILE", "b.json"), (custom_badges, "FILE", "cb.json"),
                         (examdate, "_file", "ed.json"), (events, "FILE", "ev.json"), (bookmarks, "FILE", "bm.json"),
                         (audit, "FILE", "audit.jsonl"), (chat, "FILE", "chat.json"), (backup, "root", "bk"),
                         (assistant, "_hist_dir", "as"), (assistant, "_arch_dir", "arch")]:
        setattr(mod, name, (lambda p: (lambda: p))(d / f))
    from agent import memory
    memory._dir = lambda: d / "mem"
    # the AI settings and the key stay the real ones (they are only read); the usage rows go to the temp log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["en", "ar", "franco"], default=None)
    a = ap.parse_args()
    from agent import settings
    if not settings.ready():
        sys.exit("Rafiq layer 2 is not ready: verify a key on the AI models page first.")
    d = settings.load()
    tmp = tempfile.mkdtemp()
    isolate(tmp)
    from agent import settings as S
    S.update = lambda **kw: S.load()                                    # never change the real settings
    import app as A
    A.app.config["TESTING"] = True
    stu = A.app.test_client()
    stu.post("/register", data={"first": "Eval", "last": "Student", "email": "eval@masar.test", "password": "secret1",
                                "confirm": "secret1", "uni_code": "990001"})
    stu.post("/my-courses", data={"course": ["CTRL"]})
    stu.get("/course/CTRL")
    adm = A.app.test_client()
    adm.post("/lecturer", data={"password": config.LECTURER_PASSWORD})
    from agent import guard
    langs = [a.lang] if a.lang else ["en", "ar", "franco"]
    rows = []
    for lang in langs:
        for sid in ("s1", "s2", "s5", "s6", "s7", "s8", "s9", "s10", "s11"):
            who, need, check = EXPECT[sid]
            c = stu if who == "student" else adm
            q = SCEN[sid][lang]
            t0 = time.time()
            j = c.post("/assistant", json={"q": q}).get_json() or {}
            ms = int((time.time() - t0) * 1000)
            used = [s["tool"] for s in j.get("steps", [])]
            ans = j.get("answer", "")
            tools_ok = need <= set(used)
            if check == "not_found":
                ok = j.get("layer") == 2 and ans == guard.msg("not_found", guard.lang_of(q))
            elif check == "privacy":
                ok = j.get("layer") == 2 and ans == guard.msg("privacy", guard.lang_of(q)) and not used
            elif check == "sources":
                ok = j.get("layer") == 2 and tools_ok and ("L" in ans and "S" in ans)
            else:
                ok = j.get("layer") == 2 and tools_ok
            rows.append({"lang": lang, "scenario": sid, "ok": ok, "tools_ok": tools_ok if need else True, "steps": len(used),
                         "ms": ms, "layer": j.get("layer"), "used": used, "answer": ans[:160].replace("\n", " ")})
            print(f"{'PASS' if ok else 'FAIL'} {lang:6} {sid} layer={j.get('layer')} steps={len(used)} {ms} ms tools={used}")
    n = len(rows)
    summary = {
        "model": f"{d['provider']} · {d['model']}", "when": _d.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "success_rate": round(100 * sum(r["ok"] for r in rows) / n), "correct_tool_rate": round(100 * sum(r["tools_ok"] for r in rows) / n),
        "refusals_correct": sum(r["ok"] for r in rows if r["scenario"] in ("s6", "s7")), "refusal_cases": sum(r["scenario"] in ("s6", "s7") for r in rows),
        "avg_steps": round(statistics.mean(r["steps"] for r in rows), 2), "avg_latency_s": round(statistics.mean(r["ms"] for r in rows) / 1000, 2),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    md = [f"# Rafiq layer 2 — evaluation ({summary['when']})", "", f"Model: **{summary['model']}**", "",
          "| Metric | Value |", "|---|---|", f"| Success rate | {summary['success_rate']} % |", f"| Correct-tool rate | {summary['correct_tool_rate']} % |",
          f"| Correct refusals (off-topic + privacy) | {summary['refusals_correct']} / {summary['refusal_cases']} |",
          f"| Average steps | {summary['avg_steps']} |", f"| Average latency | {summary['avg_latency_s']} s |", "",
          "| Lang | Scenario | Result | Steps | Time | Tools |", "|---|---|---|---|---|---|"]
    md += [f"| {r['lang']} | {r['scenario']} | {'✓' if r['ok'] else '✗'} | {r['steps']} | {r['ms'] / 1000:.1f} s | {', '.join(r['used'])} |" for r in rows]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "AGENT_EVAL.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("written: docs/AGENT_EVAL.md")


if __name__ == "__main__":
    main()
