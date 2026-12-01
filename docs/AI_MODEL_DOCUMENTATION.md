# Masar (مسار) — AI model documentation

Track 2 · Agentic AI · AOU AI Hackathon 2026. All numbers below come from the files the project itself writes
(`static/reports/*`, `scripts/evaluate.py`, `scripts/evaluate_agent.py`); nothing is estimated by hand.

## 1. What the system is
Masar is a study site for university courses (students, doctors, admin). **Rafiq** is its agent, in two layers:

| Layer | What it is | Why |
|---|---|---|
| 1 — intent router | rules + trained text models, no external service | always available, free, instant fallback |
| 2 — agent | an LLM that plans → calls tools → observes → answers (loop in `agent/loop.py`), three roles: Tutor, Planner, Monitor | multi-step work: study plans, quizzes, early warning |

Layer 2 works with any OpenAI-compatible model or Anthropic (key kept server-side). If it is off or fails, layer 1 answers.

## 2. Data
| Data | Size | Source / handling |
|---|---|---|
| Course slides | 5 mechatronics courses × 105 slides (7 lectures) (+ the earlier AI course) | the course's own lecture files, OCR'd and cached; the **only** source the agent may answer content questions from |
| Question banks | 420 questions per course (336 train / 84 test) | written by the course team; answer marks (✔) are removed when read |
| Search test | ≈100 exam-style queries per course (hand-labelled slide) | `data/<course>/search_test.csv` |
| Off-topic test | 40 questions per course | `data/<course>/offtopic_test.csv` |
| Slide photos | 2 100 slides, 20 courses, 140 lectures; train 1 478 / val 202 / test 420 (phone-like photos) | for "which lecture is this photo" |
| Arabic glossary | 60+ terms per course | helps Arabic / Franco-Arabic questions match English slides |
| Student activity | log rows per person | used only for that student's own mastery and for the doctor of the same course |

No personal data is used to train any model. Students' data is never given to another student (see §6).

## 3. Methods
* **Topic classifier** (which lecture does a question belong to): Naive Bayes, logistic regression and their ensemble on TF-IDF; the best per course is kept.
* **Slide search:** TF-IDF, BM25, LSA and a hybrid, compared on the search test; the best by MRR is used per course. A similarity threshold (tuned on half of the off-topic set, reported on the other half) produces **"Not found in the course"** instead of a guess.
* **Slide photo recognition:** MobileNetV2 features + Tesseract OCR text model, fused with a weight chosen on validation data.
* **Mastery:** per-topic level from answered questions with exponential decay; drives the weakest-topic lists and plans.
* **Planner:** study plan to the exam date from the weakest topics; semester planner across all courses (priority = weakness × urgency, one block per course per day, a review the day before each exam).
* **Early-warning loop (multi-agent):** Monitor finds students below a level or inactive → Planner builds each a recovery plan → a writer drafts a kind message (English / Arabic) → everything waits for the doctor's **Approve**.
* **Agent:** tool calling with a step limit, per-person settings (language, detail, quiet hours, daily minutes, memory on/off) given in the prompt and as tool defaults, so they work with any provider.

## 4. Measured quality (layer 1, test data never used for training)
| Course | Topic classifier accuracy (test 84) | macro-F1 | 5-fold CV | Search top-3 | Off-topic rejected |
|---|---|---|---|---|---|
| CTRL | 86.9 % (ensemble) | 0.869 | 84.8 % | 36 % | 22 / 40 |
| ROBO | 78.6 % (logreg) | 0.790 | 81.0 % | 39 % | 23 / 40 |
| EPLC | 83.3 % (logreg) | 0.828 | 84.5 % | 40 % | 27 / 40 |
| DLOG | 92.9 % (ensemble) | 0.928 | 92.0 % | 43 % | 33 / 40 |
| CIRC | 96.4 % (ensemble) | 0.964 | 92.3 % | 38 % | 24 / 40 |

Slide photo model (420 test photos): course 93.6 %, lecture 90.0 % (OCR + CNN fusion; CNN alone 19.8 % / 4.5 %).

**Honest reading.** Topic classification is strong. Slide search on *exam-style* questions is hard (top-1 about 18–25 %) because the
questions use different words from the slides; that is why the agent searches with English course terms and why a "Not found" answer
is preferred to a wrong one. Off-topic rejection is 55–83 %; raising the threshold trades missed answers for fewer wrong ones.

## 5. Agent evaluation (layer 2)
Run on the server with the chosen model: `python3 scripts/evaluate_agent.py` (works on a temporary copy of the data, about 40 messages).
Scenarios × languages (English, Arabic, Franco-Arabic): plan + calendar, quiz + grading, source-cited answer, not-found refusal, privacy
refusal, doctor class view, semester plan, early-warning run, reminder + e-mail proposal. Reported: success rate, correct-tool rate,
correct refusals, average steps, latency → `docs/AGENT_EVAL.md`. Offline, 80+ automated tests check the same behaviours with a scripted
tool-calling model (plans, quotas, guard, approval flow, preferences, quiet hours).

## 6. Safety, privacy and ethics
* **Grounded answers only:** content comes from the slides, with the source (`L5 · S3`); no slide → "not found".
* **Privacy guard:** a student can never read another student's data (pattern guard + tool-level checks); refusals are tested in 3 languages.
* **Human in the loop:** messages and e-mails to students are drafts until the doctor presses Approve; the agent cannot change grades or exams.
* **Quiet hours:** reminders wait for the student's own quiet hours.
* **Memory control:** a student can turn conversation memory off or erase it.
* **Secrets:** API keys live only on the server; the licence guard blocks unlicensed copies; access is role-based with an audit log.
* **Bias / fairness:** early-warning uses the student's own level and activity only, never name, gender or background; the doctor sees *why* a student is flagged.
* **Limitations:** the small question banks; search weakness on paraphrased questions; layer-2 quality depends on the model chosen.

## 7. Reproduce
```
python3 scripts/train.py         # models
python3 scripts/evaluate.py      # tables above (static/reports)
python3 scripts/evaluate_agent.py
python3 -m pytest                # 190+ tests
```
