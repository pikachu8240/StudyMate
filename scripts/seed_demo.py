"""Demo accounts and sample activity for the judges of the competition (idempotent: run it again to refresh).

    cd ~/StudyMate && python3 scripts/seed_demo.py                # create / refresh
    python3 scripts/seed_demo.py --remove                          # delete every demo account and its rows (after the judging)

Creates (university codes 990101-990103, e-mails demo.*@masar.demo):
  demo.strong / demo.average / demo.struggling   students in CTRL + ROBO with different answer histories, quiz attempts, exam date
  demo.doctor                                    a doctor who owns CTRL (class levels, at-risk list)
  demo.admin                                     a sub-admin with the care + students permissions (care dashboard, appointments)
The password comes from the environment variable MASAR_DEMO_PASSWORD (default below). It is public by design:
put NOTHING private in these accounts and run --remove when the competition is over. The activity is synthetic and
labelled "demo": it is for showing the screens, never counted as real results."""
import argparse
import csv
import os
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from core import doctors, examdate, students, wellbeing  # noqa: E402
from core.logger import log_to_excel, read_sheet  # noqa: E402

PASSWORD = os.environ.get("MASAR_DEMO_PASSWORD", "MasarDemo2026")
COURSES = ["CTRL", "ROBO"]
PEOPLE = [  # username, first, last, uni code, accuracy, days to exam
    ("demo.strong", "Demo", "Strong", "990101", 0.88, 12),
    ("demo.average", "Demo", "Average", "990102", 0.62, 8),
    ("demo.struggling", "Demo", "Struggling", "990103", 0.30, 5),
]
DOCTOR, ADMIN = "demo.doctor", "demo.admin"


def _bank(course):
    p = config.BASE_DIR / "data" / course / "question_bank.csv"
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("q_id")]


def remove():
    n = 0
    for u, *_ in PEOPLE:
        s = students.find(u)
        if s:
            from core import logger
            logger.delete_student_rows(s["code"])
            examdate.forget_student(s["code"])
            students.delete(s["code"])
            n += 1
    for d in doctors.list_doctors():
        if d["username"] in (DOCTOR, ADMIN):
            doctors.remove(d["id"])
            n += 1
    print(f"removed {n} demo accounts")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--remove", action="store_true")
    a = ap.parse_args()
    if a.remove:
        return remove()
    rnd = random.Random(2026)
    made = []
    for user, first, last, uni, acc, days in PEOPLE:
        s = students.find(user)
        if not s:
            s, err = students.register(first, last, f"{user}@masar.demo", PASSWORD, username=user, uni_code=uni)
            if err:
                print("skip", user, err)
                continue
        students.set_courses(s["code"], COURSES)
        have = [r for r in read_sheet("Answers") if r.get("student_code") == s["code"]]
        if not have:
            now = datetime.now()
            for course in COURSES:
                bank = _bank(course)
                if not bank:
                    continue
                mastery = {}
                for i in range(60):
                    q = rnd.choice(bank)
                    ok = rnd.random() < acc + (0.1 if i > 30 else 0)         # a little progress over time
                    m = mastery.get(q["topic"], 0.3)
                    m = min(1.0, m + 0.12) if ok else max(0.0, m - 0.06)
                    mastery[q["topic"]] = m
                    t = (now - timedelta(days=rnd.randint(0, 13), hours=rnd.randint(0, 20))).strftime("%Y-%m-%d %H:%M:%S")
                    log_to_excel("Answers", {"time": t, "student_code": s["code"], "question_id": q["q_id"], "topic": q["topic"], "correct": int(ok),
                                             "hints_used": 0 if ok else rnd.randint(0, 2), "mastery_after": round(m, 2), "course": course})
                for k in range(3):
                    sc = max(20, min(100, int(100 * acc + rnd.randint(-8, 8) + 4 * k)))
                    t = (now - timedelta(days=9 - 3 * k)).strftime("%Y-%m-%d %H:%M:%S")
                    log_to_excel("Exams", {"time": t, "student_code": s["code"], "attempt_id": f"demo{s['code']}{course}{k}", "n_questions": 10,
                                           "correct": sc // 10, "score_pct": sc, "duration_sec": rnd.randint(300, 900), "lang": "en", "wrong": "", "course": course})
        examdate.set_(s["code"], "CTRL", date.today() + timedelta(days=days))
        made.append((user, "student"))
    # doctor owning CTRL + sub-admin for the care area
    for uname, name, role, perms in ((DOCTOR, "Demo Doctor", "doctor", None), (ADMIN, "Demo Care Admin", "admin", ["care", "students"])):
        d = next((x for x in doctors.list_doctors() if x["username"] == uname), None)
        if not d:
            did, _ = doctors.add(name, f"{uname}@masar.demo", uname, PASSWORD, role=role, perms=perms)
        else:
            did = d["id"]
        made.append((uname, role))
        if role == "doctor":
            info = config.course_paths("CTRL").info
            import json
            meta = json.loads(info.read_text(encoding="utf-8")) if info.exists() else {}
            meta["owner"] = did
            info.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    # one care appointment so the admin dashboard is not empty
    s = students.find("demo.struggling")
    if s and not wellbeing.mine(s["code"], upcoming_only=True):
        day = date.today() + timedelta(days=1)
        while day.weekday() in (4, 5):                                        # Friday / Saturday are not working days
            day += timedelta(days=1)
        wellbeing.book(s["code"], "Demo Struggling", day.isoformat(), "10:00", note="Demo: stressed before the control exam", category="academic", course="CTRL", level_pct=30)
    print("Demo accounts (password:", PASSWORD, ")")
    for u, r in made:
        print(" ", u, r)
    print("Sign in: students at /start with the username; the doctor and the sub-admin at /lecturer with their username.")


if __name__ == "__main__":
    main()
