# 1E Course Study Assistant project (Masar, formerly StudyMate) — Volume 1 and Volume 2

**StudyMate · AI Lab Project 1E · Benha University, Faculty of Engineering, Mechatronics**
**Owner:** Ahmed Esam Yahia (Ahmed Hallawa) · GitHub `pikachu8240` · © 2026, all rights reserved (see `LICENSE`)
**Last updated:** {{UPDATED}} (Africa/Cairo)

This file tells the whole story of the project, from the first prototype to today, in the order it happened.
*Volume 1* is the first working chat ("1E Course Study Assistant project v1", 9–11 Nov 2026); *Volume 2* is the second one
("v2", 11 Nov 2026 → today). The current state of every feature is in `MAIN.md`; the numbers are in `docs/TRAINING_RESULTS.md`.

---

## Volume 1 — from the idea to a hosted site (9 → 11 Nov 2026)

### 1.1 The assignment
Project 1E of the AI Lab course asks for a *Course Study Assistant*: answer **only from the lecture slides with the source**, detect the
**topic** of each question, give **practice with hints**, track the **level per topic**, suggest **what to study next**, and say **"Not found"**
instead of inventing. The work is graded by the teaching assistant and the lecturer.

### 1.2 Prototype and data (early November)
* Demo content first, then the real **Artificial Intelligence** course: 7 lecture PDFs → **200 slide passages**, **12 topics**, a 72-question practice bank,
  360 (later 466) hand-written labelled questions and test sets.
* Models: **TF-IDF / BM25** slide search with a "Not found" gate; a topic classifier (**Logistic Regression 88.9 %** vs Naive Bayes 86.1 % at that time);
  mastery levels red / amber / green; an Excel activity log; an evaluation suite.
* A 10-slide presentation outline (plain theme, to be styled in Canva).

### 1.3 Version 1 — the Flask site (9 Nov 16:10)
Ask, Practice, Progress, Evaluation and a lecturer Dashboard; sign-in with a student code; Excel log (`logs.xlsx`).

### 1.4 Version 2 — the same day
* **Arabic interface (RTL)** and **dark mode**; several courses (Automotive Engineering **MAM 336** from scanned PDFs read with **OCR**).
* Guest mode, lecturer-only evaluation, admin help; Lecturer and Admin merged into one admin area hidden from students.
* **Doctor accounts** with private codes and per-doctor courses; random passwords; doctors change their own password; private **Google Sheet** mirror.
* Searchable course drop-down; delete one or many lectures, or a whole course.
* E-learning **dashboard design study** (Dribbble): the "Edu" teal dashboard chosen as the inspiration for the student home.

### 1.5 Hosting (9 → 11 Nov)
Hugging Face Spaces (Docker became paid) → Render (needed a card) → **PythonAnywhere** (free). Repository moved from `ahmedhallawa82/StudyMate`
to `pikachu8240/StudyMate`. Updating = `git pull` + Reload; the recurring problem "`logs.xlsx` blocks git pull" got its one-line fix.

### 1.6 Explanations and guides written in Volume 1
The four search methods (TF-IDF, BM25, LSA, Hybrid) explained; Arabic guides to the architecture, the files and how to change them; PythonAnywhere
free-plan limits (512 MB, outbound allow-list, monthly renewal); password-recovery e-mail templates (English e-mails).

### 1.7 Left open at the end of Volume 1
The **Exams** feature (bilingual question banks uploaded by doctors, random timed exams) — started (PDF Arabic text extraction research) and finished in Volume 2.

---

## Volume 2 — from exams to twenty courses (11 → 16 Nov 2026)

### 2.1 Accounts and exams (11 Nov)
Username + password accounts, register, forgot password (strong password e-mailed), remember me, 5-try lock with a support pop-up; **exams**
(PDF / Word / Excel / CSV banks, Arabic + English paired by number, answer-key-only files, random timed exams, autosave, essay grading by similarity);
translation; materials; students choose their courses and each doctor sees only his students; the student home dashboard; calendar with exam
scheduling; notifications; profile with photo; **LSA and hybrid search**; support inbox; strong-password generator; **25 badges**; mistakes review;
direct **chat**.

### 2.2 The Edu design and the Study Studio (11–12 Nov)
Light dashboard UI, icon navigation with tooltips, two-panel sign-in, **Study Studio** (summary, flash cards, quiz, terms table + Excel, concept map,
infographic, revision slides, read-aloud), help page with editable FAQ, hidden password-protected **AI-models page**, slate-blue palette,
automatic evaluation after every upload, videos, Colab notebooks, optional neural search, doctor insights (unanswered questions, students at risk),
OCR of slide pictures, quick search, admins with permissions.

### 2.3 Reports and stronger models (12 Nov)
Saved questions, study plan, announcements, weekly report, activity log; two-step registration (university code / doctor request); guest removed;
delete students; improvement round of the models (bigger tests, student query variants, leak-free threshold); the final academic report;
**ask with a photo** (OCR); the **data vault**.

### 2.4 One design and safety (14 Nov)
One design kit (line icons, one search field, chips, tabs, empty states, micro-interactions); **danger zone** (scheduled, cancellable deletion);
**site visitors** page (device, system, browser, country and provider from an offline database).

### 2.5 SQLite, Rafiq and My files (14–15 Nov)
The log moved from Excel to **SQLite** (`logs.db`); the chat assistant **Rafiq** (free intent router in English, Arabic and Franco, permission
filter, saved conversation); header menus fixed; **My files** (students upload their own notes → summary, cards, quiz, mind map, notes).
Defense reports (Arabic and English) and the 28-slide presentation; repository made **private**. **The project was defended on 15 Nov 2026.**

### 2.6 The Mechatronics courses (15 Nov)
Seven courses from the lecturer's material (49 lectures, 2,940 questions) replaced the AI and MAM 336 data; models trained and evaluated per course;
README rewritten with a dated change log; the rule *every change → GitHub + README + change log with date and time* started.

### 2.7 16 Nov — MAIN file, new features, twenty courses
* `MAIN.md` and its illustrated Arabic PDF.
* **Exam countdown** (own exam date → days left, plan spread to the exam with a review day); **exams close themselves** when time is over
  (+ a running-exam bar on other pages); studio quiz topped up from the question bank; **daily backups** of the site and of every user
  (archive icon, page per role, restore for the main admin).
* **Twenty courses** (material v7): 140 lectures, 2,100 slides, 8,400 questions; the course-code Excel in the lecturer's folder updated.
* **Stronger models:** slide JSON text, NB + LR ensemble, model chosen on training CV, search index expanded with training questions
  → topic model **87.7 %** (from 84.0 %), search Top-3 **90.1 %**, off-topic refused 386 / 400.
* **Image model** CNN (MobileNetV2 transfer learning) + OCR text model, fused: **90.0 %** of 140 lectures on unseen slide photos (from 26 %);
  used on the site after "Ask with a photo".
* Rafiq conversations page for the main admin; visitors 10 per page with numbered pages; new course cards; Read / Remove buttons for uploads;
  dark-mode and header-link fixes; `LICENSE` (view and grading only), `AUTHORS.md`, `CITATION.cff`; commits under the owner's GitHub account.
* Five name / logo / colour-palette proposals; the owner chose **Masar · مسار** with the *Indigo Route* palette → the site was renamed (logo, colours, texts, e-mails), and a licence-key gate was added.

### 2.8 20 Nov — the Masar deliverables
* `docs/defense/Masar_Presentation.pptx` (+ `.pdf`, in the repository): 36 slides in the Masar theme with speaker notes — StudyMate → Masar, version history, the three workflows, topic model 87.7 %, search, "Not found" 386 / 400, image model 26 % → 90 %, mastery, plan, exams, backups, licence.
* `docs/Masar_Report_AR.pdf`: the full Arabic report for the teaching assistant (67 pages, 117 figures) — old vs new name, the three workflows, every algorithm; replaces Masar_MAIN_AR.pdf.
* `docs/video/Masar_Demo.mp4`: a 7 min 53 s demo recorded on the site — animated intro and story, then the student (Ahmed Hallawa), doctor and admin workflows with captions and animated cards explaining every algorithm.

### 2.9 What is still open
See `MAIN.md` §17: CSRF tokens and secret rotation, Rafiq layer 2,
the real five-student test, `geoip2fast` / `python-pptx` / Tesseract on PythonAnywhere.

---

## Every change, by volume (Cairo time)
