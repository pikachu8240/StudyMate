---
title: "Masar (مسار): an agentic AI companion for university students"
subtitle: "AOU AI Hackathon 2026 · Track 2: Agentic AI & Autonomous Intelligent Systems · Project proposal"
---

# 1. Summary

**Masar** is a study platform for university courses, led by **Rafiq (رفيق)**, an agent that works in two layers. Rafiq explains a lecture from the course's own slides (and says "not found in the course" instead of guessing), builds a study plan from the student's real levels, writes quizzes and grades them, remembers the exam date, reminds the student, messages the right doctor, notices a student who is falling behind, and, in a private Care tab, listens to a student who is under stress and connects them to a human counsellor. It works in **Arabic (including Egyptian dialect and Arabic typed in Latin letters), and English**.

| | |
|---|---|
| Track | 2: Agentic AI & Autonomous Intelligent Systems |
| Users | Students, doctors (teaching staff), care counsellor / admin |
| Live demo | *(link of the hosted site)*, demo accounts in section 9 |
| Code | github.com/pikachu8240/studymate (private; access on request) |
| Languages | Arabic, English; Franco-Arabic is understood |
| Content today | 5 mechatronics courses, 105 slides each, 420 questions each |

**One sentence for the judges:** the agent decides *what to do* (it picks tools, plans, re-plans), but every step that can hurt a person (a crisis alert, a message to a student, a grade) is guarded by rules and a human, so the system is useful and safe at the same time.

![Student home](screenshots/c01_student_home.jpg){width=95%}

# 2. The problem

* A student with one question at 11 pm cannot reach a doctor; generic chatbots answer from the internet, not from *this* course, and sometimes make things up.
* Doctors do not see who is falling behind until the exam.
* Students who are stressed rarely write to anyone; when they do, a message about a crisis must reach a human *immediately*, whether or not an AI service is available.
* Most tools are English-only; our students write Arabic, Egyptian dialect and Arabic in Latin letters.

# 3. How Rafiq works (the agent)

| Layer | What it is | Why it exists |
|---|---|---|
| 0: care rules | fixed rules in `core/care.py`; run first on every message, with no model | a crisis message always alerts the care team, the course doctors and shows the hotline |
| 1: intent router | trained text models (16 classes) + quick actions, no external service | free, instant, always available; acts without an LLM (plan, exam date, reminder, message the doctor) |
| 2: agent | an LLM that plans, calls tools, observes the result and answers (`agent/loop.py`), in three roles: Tutor, Planner, Monitor | multi-step work: study plans, quizzes, early-warning |

**Tools the agent can call** (`agent/tools.py`): search the slides, read the student's mastery, get/set the exam date, build a plan, add a calendar event, generate and grade a quiz, make a study summary, read a slide photo (OCR + image model), build a semester plan, open a page, message the student's doctor, request wellbeing support; for doctors: class mastery, early-warning run, propose an alert (a *proposal*: nothing is sent until the doctor presses Approve).

**Multi-agent loop:** *Monitor* finds students below a level or inactive, *Planner* builds each a recovery plan, a *writer* drafts a kind message in English or Arabic, and everything waits for the doctor's approval.

![Workflow of the assistant](screenshots/wf_assistant.png){width=90%}

# 4. Item-by-item against the judging criteria

For each criterion: **what we did · does it exist · where · evidence · honest gap.**

## 4.1 Innovation (20 %)

| Item | What we did | Exists? | Where |
|---|---|---|---|
| Agent built around the course, not the internet | answers only from the course slides with the source (`L5 · S3`); no slide → "Not found in the course" | yes | `agent/guard.py`, `core/search.py` |
| Arabic-first, dialect and Franco | Franco-Arabic is converted to Arabic, Egyptian phrases and spelling variants are trained | yes | `core/franco.py`, `core/rafiq_nlu.py` |
| Study and care in one agent | the same Rafiq that plans an exam also notices stress and routes the student to a counsellor | yes | `/wellbeing`, `core/care.py`, `core/wellbeing.py` |
| Safety by design | crisis and privacy handled by rules *before* any model | yes | `core/care.py`, `agent/guard.py` |
| Photo of a slide → which lecture | MobileNetV2 + OCR fusion: course 93.6 %, lecture 90.0 % on 420 test photos | yes | `core/photorouter.py` |
| Layer 1 acts without an LLM | plan, exam, reminder (with e-mail) and doctor message work with no key | yes | `core/quick.py` |

**Gap:** a study assistant by itself is not new; the differences are the grounded answers, Arabic/dialect support and the human-in-the-loop care path.

## 4.2 Technical excellence (20 %)

| Item | What we did | Exists? | Where / number |
|---|---|---|---|
| Working full-stack application | Flask, ~140 routes, 68 pages, roles (student / doctor / sub-admin / admin), audit log | yes | `app.py` |
| Automated tests | pytest suite, **238 tests** (one skipped) run before every push | yes | `tests/` |
| Any LLM provider | one client for OpenAI-compatible APIs and Anthropic; keys kept server-side; fail-over to a backup provider | yes | `agent/llm.py`, `agent/providers.py` |
| Cost and abuse control | step limit, daily limit per user, monthly token budget, every call logged with cost | yes | `agent/settings.py`, `agent/usage.py` |
| Security | password hashing, role checks on every route, licence guard, secrets never in the repo; doctors only see their own courses | yes | `README.md` §9 |
| Offline evaluation of the safety rules | 111 labelled cases, repeatable in a second with no key | yes | `scripts/evaluate_guards.py` |

**Gap:** data lives in JSON files plus SQLite (fine for hundreds of students); the migration plan is in section 4.5.

![Doctor's data page: weakest topics, mastery per topic and students who need attention](screenshots/c05_doctor_dashboard.jpg){width=90%}

## 4.3 AI methodology (20 %)

| Item | What we did | Exists? | Result |
|---|---|---|---|
| Agent loop | plan → tool call → observe → answer; step limit; three roles; settings (language, detail, quiet hours, memory) given in the prompt and as tool defaults | yes | `agent/loop.py`, `agent/agents.py` |
| Grounding and refusal | threshold on slide similarity; below it the answer is "Not found" | yes | off-topic rejected 22–33 of 40 per course |
| Topic classifier per course | Naive Bayes, logistic regression and ensemble on TF-IDF, best kept per course | yes | accuracy 78.6–96.4 %, macro-F1 0.79–0.96 |
| Slide search | TF-IDF, BM25, LSA, hybrid; best by MRR per course | yes | top-3 36–43 % on hard exam-style queries (honestly weak) |
| Care / intent model (layer 1) | 16 classes on **real public datasets only** (6 sources, 179,375 unique real messages) + spelling variants (training only) + team phrases for Masar-only commands | yes | test accuracy 76.2 %, macro-F1 0.801, train/test gap 0.096; everyday messages wrongly sent to care: 1.0 % |
| Leakage control | split by group; variants of a message never fall in validation or test; model chosen on validation, reported on test | yes | `core/rafiq_nlu.py`, `docs/CARE_MODEL.md` |
| Safety rules measured | privacy guard, crisis rules, layer-1 actions, after-rules on the model's answer, with and without the rules | yes | `docs/AGENT_GUARDS_EVAL.md` (111 cases) |
| Live tool-choice rate of the agent | `scripts/evaluate_agent.py`: 9 scenarios × 3 languages with the real model; reports success, correct-tool rate, refusals, steps, latency | script ready, **run pending** with the demo key | `docs/AGENT_EVAL.md` |
| Human in the loop | proposals wait for the doctor's Approve; the agent cannot change grades or exams | yes | `agent/tools.py` |
| Fairness | early-warning uses only the student's own level and activity, never name, gender or background; the doctor sees why a student is flagged | yes | `agent/autopilot.py` |

**Honest limits:** the Egyptian-tweet sample from the team is tiny (25 messages, 32 % accuracy), so we do not claim dialect accuracy beyond the public test sets; the slide search is weak on paraphrased questions; layer 2 quality depends on the model chosen.

## 4.4 Real-world impact (15 %)

| Item | What we did | Exists? | Where |
|---|---|---|---|
| Student: always-available help grounded in the course | questions, quizzes, plans, reminders, exam countdown | yes | course pages, `/plan`, `/practice` |
| Student: care space | private chat with Rafiq, counsellor booking Sunday to Thursday 09:00–14:00, one student per hour slot, hotline shown | yes | `/wellbeing` |
| Care team: dashboard | students who wrote this week, urgent cases, emotional / academic / health split, today's and upcoming sessions, private notes, counsellor hours | yes | `/care` |
| Doctor: who needs help | weakest topics, mastery per topic, students below 40 % or inactive for 7 days, one-click reminder | yes | `/dashboard`, `/overview` |
| Equity | free-model friendly (layer 1 needs no key); Arabic-first | yes | design choice |

**Gap, stated plainly:** the platform has not yet been used by a real class. A one-semester **pilot** is planned (section 6): one course, two doctors, the faculty counselling unit, measured by weekly active students, change in practice accuracy and time to first human reply on a care case. Demo data in the live site is synthetic and labelled so.

![Care dashboard for the counsellor](screenshots/c04_care_dashboard.jpg){width=85%}

## 4.5 Scalability (10 %)

| Stage | Users | Change | Effort |
|---|---|---|---|
| 1: now | up to 500 | single server, JSON + SQLite WAL, scheduled backups | done |
| 2 | up to 5,000 | accounts, chats, notifications to PostgreSQL (the access layer is already isolated per module); 2+ workers behind a load balancer | 1–2 weeks |
| 3 | up to 50,000 | Redis for sessions, rate limits and agent memory; object storage for uploads and backups; a job queue for e-mail, early-warning runs and model calls | 2–3 weeks |
| 4 | many universities | multi-tenant: one course catalogue per faculty, a tenant id on every row, per-tenant branding and AI budget | 3–4 weeks |

**Already helping:** course content is read-only and caches well; models load once per worker; layer 1 answers most messages with no external call; the model is a setting, so a cheaper or local model (Ollama) can replace a paid one with no code change; usage is logged with cost. **Known limit:** JSON file writes are locked per process, which is why stage 2 comes first. Full plan: `docs/SCALABILITY.md`.

## 4.6 User experience (10 %)

| Item | What we did | Exists? | Where |
|---|---|---|---|
| Arabic / English with right-to-left layout | full interface in both | yes | `core/i18n.py` |
| Themes, dark mode, glass mode, per-user UI options | per-person settings | yes | `/settings` |
| Floating Rafiq chat on every page, quick-action chips | one click for plan, quiz, exam date | yes | `static/js/assistant.js` |
| "Wrong answer" button | the student reports a bad answer anonymously; the admin sees it and can teach Rafiq | yes | `core/rafiq_feedback.py` |
| Care tab designed for privacy | what the student writes stays between them and Rafiq unless it is serious; the page says so | yes | `templates/wellbeing.html` |
| Notifications, calendar, exam countdown, exam-day good-luck note, cheer after a good exam | yes | `core/reminders.py` |

**Gap:** not yet tested with real students; we plan five 20-minute sessions before the final round.

![Care tab for the student](screenshots/c03_care_tab.jpg){width=80%}

## 4.7 Presentation (5 %)

| Item | Status |
|---|---|
| Demo video (up to 5 minutes, working project) | script ready (`docs/VIDEO_SCRIPT.md`), to be recorded by the team on the live site |
| Demo link with demo accounts | accounts are created by `scripts/seed_demo.py` (section 9) |
| Proposal | this document |
| GitHub link (optional) | the repository is private; access can be given to the judges |

# 5. Safety, privacy and ethics

* **Grounded answers only:** content comes from the slides with the source; no slide → "Not found in the course".
* **Crisis handling is never delegated to a model:** the rules run first on every message; an urgent alert reaches the care admin and the course doctors even when no AI service is connected.
* **Privacy guard:** a student cannot read another student's data (pattern guard + tool-level checks); tested in three languages (20/20 refused, 0/21 of the student's own requests refused wrongly in our test set).
* **Human in the loop:** messages and e-mails to students are drafts until the doctor approves; the agent cannot change grades.
* **Layer 2 in the Care tab only writes a friendly sentence** for ordinary messages; it cannot raise or cancel an alert; its output is filtered (no links, phone numbers, medicine or diagnosis) and it has a daily cap.
* **Not a therapist:** Rafiq says so, shows the hotline and offers a human counsellor.
* **Data:** no personal data is used to train any model; students' data is visible only to the student and to the doctors of their own courses.

# 6. Pilot plan and metrics (after acceptance)

| Metric | How it is measured | Source |
|---|---|---|
| Weekly active students | distinct students per week | Visits log |
| Learning | change in practice accuracy and number of green topics per student | Answers log |
| Early help | days between "student flagged" and the doctor's first action | audit log |
| Care | time from a care message to a human reply; booked vs completed sessions | `/care` statistics |
| Trust | share of answers reported "wrong" | `core/rafiq_feedback.py` |

# 7. Roadmap

Next 4 weeks: a pilot class; run the live agent evaluation and publish its table; PostgreSQL migration of accounts and chats; counsellor e-mail and session reminders. Next semester: more courses and a second faculty (multi-tenant stage).

# 8. Team and supervision

*(to be completed from the endorsement letter: team members, supervisor, faculty)*

# 9. Demo access for the judges

Accounts are created with `python3 scripts/seed_demo.py` and removed with `--remove` after the judging. The password is set by the team in `MASAR_DEMO_PASSWORD`.

| Account | Role | What to look at |
|---|---|---|
| `demo.strong`, `demo.average`, `demo.struggling` | students (CTRL + ROBO) | different mastery levels; ask Rafiq for a plan, a quiz, the Care tab |
| `demo.doctor` | doctor of CTRL | data page, students who need attention, class mastery |
| `demo.admin` | sub-admin with care permission | Care dashboard, appointments, counsellor hours |

The activity in these accounts is synthetic and only shows the screens.

![My progress: topic levels, what to study next, spaced-repetition reviews](screenshots/c02_progress.jpg){width=85%}
