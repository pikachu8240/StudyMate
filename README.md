# StudyMate — AI Course Study Assistant

**AI Laboratory · Project 1E (Course Study Assistant)** · Benha University, Faculty of Engineering — Mechatronics, Systems and AI Automation Program
**Author:** Ahmed Esam Yahia · **Live site:** <https://ahmedhallawa.pythonanywhere.com> · **Code:** <https://github.com/pikachu8240/StudyMate> (private)

StudyMate answers a student's question **only from the lecture slides of his course**, always shows the **lecture and slide** it used, and says
**"Not found in the course"** instead of inventing an answer. Around that core it is a complete study site for three kinds of users — **students**,
**doctors** and **administrators** — in **English and Arabic**, light and dark mode, on computers and phones.

| Ask: answer only from the slides | Not found in the course | Study Studio |
|---|---|---|
| ![ask](docs/screenshots/11_ask_found.jpg) | ![nf](docs/screenshots/12_ask_notfound.jpg) | ![studio](docs/screenshots/16_studio.jpg) |

---

## Contents
1. [The problem and the idea](#1-the-problem-and-the-idea)
2. [The data: seven Mechatronics courses](#2-the-data-seven-mechatronics-courses)
3. [AI models and results](#3-ai-models-and-results)
4. [Features — student, doctor, administrator](#4-features)
5. [Workflows](#5-workflows)
6. [Architecture and technology](#6-architecture-and-technology)
7. [How the project evolved (from the first Flask prototype to today)](#7-how-the-project-evolved)
8. [Problems met and how they were solved](#8-problems-met-and-how-they-were-solved)
9. [Security and privacy](#9-security-and-privacy)
10. [Run, test and deploy](#10-run-test-and-deploy)
11. [Project layout](#11-project-layout)
12. [Limitations and future work](#12-limitations-and-future-work)
13. [Documents delivered with the project](#13-documents-delivered-with-the-project)

---

## 1. The problem and the idea

* Before an exam, students do not know which topics they really understand.
* General chatbots answer from the open internet: fluent, confident, and often outside the course or simply wrong.
* Hundreds of PDF slides are hard to search; a keyword search fails when the student uses other words.
* The lecturer cannot see what students ask or where they are weak.

The project sheet (Project 1E) asks for a tutor that **answers only from the slides with the source**, **detects the topic** of each question,
gives **practice with hints**, **tracks the level per topic**, **suggests what to study next**, and **says "Not found"** instead of inventing.
StudyMate does all of that with small, explainable models that run on free hosting, and adds everything a real course needs around it.

## 2. The data: seven Mechatronics courses

The site now runs on seven courses of the Mechatronics program. Each course has 7 lectures (15 slides each) and a question bank of
**420 questions** (37 multiple-choice + 23 true/false per lecture) with the correct answer and a short explanation.

| Code | Course | العربية | Lectures | Slides | Bank questions |
|---|---|---|---|---|---|
| AUTO | Automotive Engineering | هندسة السيارات | 7 | 105 | 420 |
| AUTN | Autonomous Systems Engineering | هندسة الأنظمة الذاتية | 7 | 105 | 420 |
| BIOM | Biomechatronics | الميكاترونكس الحيوية | 7 | 105 | 420 |
| CTRL | Control Systems Engineering | هندسة نظم التحكم | 7 | 105 | 420 |
| ROBO | Robotics Engineering | هندسة الروبوتات | 7 | 105 | 420 |
| SENA | Sensors and Actuators | الحساسات والمشغلات | 7 | 105 | 420 |
| EPLC | Embedded Systems and PLC Automation | النظم المدمجة وأتمتة المتحكمات المنطقية المبرمجة | 7 | 105 | 420 |
| | **Total** | | **49** | **735** | **2,940** |

Everything the models were trained and tested on is in the repository:

| File | Content |
|---|---|
| `data/<CODE>/lectures/*.pdf` | the lecture slides |
| `data/<CODE>/question_bank_source/*.pdf` | the original question banks (questions only, and questions with answers) |
| `data/<CODE>/questions_labeled.csv` | the 420 questions labelled with their lecture, each marked **train** or **test** |
| `data/<CODE>/passages.csv` | one row per slide: the text the search answers from |
| `data/<CODE>/topics.csv` | one topic per lecture, English and Arabic names, prerequisites |
| `data/<CODE>/exams/bank.json` | the exam bank (420 questions with correct answers) |
| `data/<CODE>/question_bank.csv` | practice questions with two hints each |
| `data/<CODE>/offtopic_test.csv` | 40 questions outside the course (English + Arabic) that must be refused |
| `models/<CODE>/` | trained topic classifier, search index, tuned "Not found" threshold |
| `static/reports/<CODE>/` | metrics (JSON), confusion matrices, F1 per lecture |

The whole build is one script: `python scripts/build_mechatronics.py "<Course Material folder>"` → [docs/TRAINING_RESULTS.md](docs/TRAINING_RESULTS.md).

> **The original course.** The project was first built and evaluated on the *Artificial Intelligence* course (7 lectures, 200 slide passages,
> 466 hand-written labelled questions). That course is kept in `data/AI` for the automatic tests and the November report, and hidden from the site.

## 3. AI models and results

| Component | Method | Where |
|---|---|---|
| Slide search | **TF-IDF + cosine similarity** (default), **BM25**, **LSA** (TruncatedSVD), **Hybrid**, optional neural embeddings (fastembed) | `core/search.py` |
| "Not found" gate | best similarity ≥ θ **and** ≥ c of the question's words exist in the course (typos tolerated); θ and c tuned by grid search on training data only | `core/search.py` |
| Topic classifier | TF-IDF (word 1–2-grams + character 3–5-grams) → **Multinomial Naive Bayes** / **Logistic Regression** | `core/classifier.py` |
| Topic re-ranking | slide score × (1 + w · P(topic)) | `core/search.py` |
| Mastery model | m ← m + 0.35 (outcome − m); outcome 1 / 0.7 / 0.4 / 0 for no hint / one / two hints / wrong; red < 0.40 ≤ amber < 0.70 ≤ green | `core/mastery.py` |
| Study next + spaced review | weakest topic whose prerequisites are green; reviews after 1, 3, 7 days | `core/topics.py`, `app.py` |
| Arabic questions | course-term glossary → English slide terms | `core/search.py` |
| Images | OCR (Tesseract) for picture-only slides and questions sent as photos; **CNN** (MobileNetV2 transfer learning on Colab) for lecture pictures | `core/photoq.py`, `notebooks/` |
| Exam grading | answer key for MCQ / true-false; essays by text similarity + keywords (full / half / zero) | `core/exams.py` |
| Study Studio | extractive summary, key terms, definitions, flash cards, cloze quiz, mind map — built from the slides, nothing invented | `core/studio.py` |
| Chat assistant **Rafiq** | intent router (English / Arabic / Franco), permission filter, falls back to slide search | `core/assistant.py` |
| My files | per-student index over his own notes + topic tagging with the course classifier | `core/myfiles.py` |

### 3.1 Results on the seven Mechatronics courses
84 held-out bank questions per course (20 %, never used in training or tuning). Full tables and every confusion matrix: [docs/TRAINING_RESULTS.md](docs/TRAINING_RESULTS.md).

| Course | Naive Bayes acc. | Log. Regression acc. | Macro-F1 (kept model) | Search Top-1 / Top-3 (lecture) | Off-topic refused |
|---|---|---|---|---|---|
| AUTO | 84.5 % | 79.8 % | 0.841 (NB) | 72.6 % / 76.2 % | 19 / 20 |
| AUTN | 89.3 % | **90.5 %** | 0.901 (LR) | 83.3 % / 90.5 % | 18 / 20 |
| BIOM | 88.1 % | 84.5 % | 0.881 (NB) | 70.2 % / 75.0 % | 20 / 20 |
| CTRL | 78.6 % | 82.1 % | 0.827 (LR) | 83.3 % / 88.1 % | 17 / 20 |
| ROBO | 79.8 % | 81.0 % | 0.806 (LR) | 56.0 % / 70.2 % | 20 / 20 |
| SENA | **91.7 %** | 88.1 % | 0.917 (NB) | 79.8 % / 97.6 % | 18 / 20 |
| EPLC | 76.2 % | 76.2 % | 0.761 (NB) | 71.4 % / 79.8 % | 17 / 20 |
| **Mean** | **84.0 %** | **83.2 %** | | | **129 / 140** |

![summary](static/reports/mechatronics_summary.png)

| CTRL · Logistic Regression | SENA · Naive Bayes | AUTN · Logistic Regression |
|---|---|---|
| ![](static/reports/CTRL/confusion_matrix_logreg.png) | ![](static/reports/SENA/confusion_matrix_nb.png) | ![](static/reports/AUTN/confusion_matrix_logreg.png) |

Chance level with 7 lectures is 14.3 %. Search counts a question as correct when the slide shown comes from the question's lecture; refused course
questions count as wrong. Robotics is the hardest course for word search (formula-heavy slides with little text), which is why it has the lowest Top-1.

### 3.2 Results on the original AI course (November report)
| Measure | Result |
|---|---|
| Topic classifier, 94 held-out questions | Logistic Regression **91.5 %** (macro-F1 0.913) · Naive Bayes 84.0 % · 5-fold CV 91.2 % |
| Search, 94 hand-written questions | TF-IDF Top-1 **80.9 %** · BM25 Top-3 **90.4 %** |
| Improvement round (index expansion with student phrasings) | Top-1 75.5 % → 80.9 % |
| Off-topic | 10 / 10 required questions refused · 22 / 25 unseen refused |
| Robustness | typos 89.4 % · Arabic questions 10 / 10 |
| Image CNN (offline run, 250 pictures, 7 classes) | 26 % (chance 14 %): too few pictures per lecture — OCR is more useful than appearance |
| Ask with a photo | 6 / 6 test pictures handled (screenshot, tilted phone photo, slide photo, Arabic print, drawing without text, blurred text) |

The AI-models page of the site (main administrator, second password) shows the automatic evaluation of every course: Top-1 / Top-3 / MRR of the four search methods, the off-topic test and the history after each upload.

![models](docs/screenshots/33_evaluation.jpg)

### 3.3 Colab notebooks
| Notebook | |
|---|---|
| Search models (TF-IDF / BM25 / LSA / Hybrid + classifier, upload your own PDFs) | `notebooks/StudyMate_Search_Models.ipynb` |
| Lecture-image recognition (extract pictures → CNN → image search) | `notebooks/StudyMate_Image_Recognition.ipynb` |
| End-to-end test of the site | `notebooks/StudyMate_Colab_Test.ipynb` |

## 4. Features

### Student
| Feature | What it does |
|---|---|
| **Ask** | question in English, Arabic or as a **photo** (OCR) → detected topic + confidence, a quick answer built only from the retrieved slides, the 3 best slides with lecture · slide and the slide image; "was this helpful?"; save the question |
| **Not found** | off-topic questions are refused with a clear message |
| **Practice** | questions per topic with two hints; every answer updates the topic level |
| **Progress** | every topic red / amber / green; "study next" with the reason; spaced reviews |
| **Study plan** | day-by-day plan from the weak topics |
| **Study Studio** | per lecture: flash cards, quiz, mind map, summary, key terms, videos, exams, progress, course files, ask with a photo |
| **My files** | upload own notes / summaries / slides (PDF, Word, PowerPoint, text, photos) → summary, terms, cards, quiz, mind map, search inside them, and notes: topics not covered, weak topics present in the files with pages to read, which lecture each file follows |
| **Exams** | choose the number of questions → random questions, timer = sum of their minutes, autosave and resume, automatic grading, result with mistakes |
| **Rafiq** (assistant) | round button on every page: "I need exams" / «عايز امتحانات» / "3ayez emtehan" → answer + button to the page; course questions go to the search; conversation saved |
| Motivation | 25 automatic badges + badges made by the doctor, day streak, notifications, calendar |
| Communication | chat (after the other side accepts), announcements, support button |
| Account | profile photo and name, password change, delete my account; Arabic / English, light / dark, phone layout |

### Doctor
| Feature | What it does |
|---|---|
| Account | request with department → approved by the main administrator; sees **only his own courses** |
| Content | upload lecture PDFs → passages, topics, index and automatic evaluation are rebuilt; videos and YouTube links |
| Exams | upload a bank (PDF / Word / Excel / CSV, Arabic and English paired by number), answer key, minutes per type, essay marks; read and export attempts |
| Data dashboard | most asked topics, lowest practice scores, students per colour, visits, **students at risk** with a reminder button, questions follow-up |
| Weekly report | per course: totals, questions the slides could not answer |
| Announcements, calendar, chat, custom badges, download the log as Excel (his courses only) |

### Main administrator (and sub-administrators with chosen permissions)
| Feature | What it does |
|---|---|
| Accounts | approve doctors, add sub-admins with 9 permission ticks, manage students, list of official course codes |
| AI models page | second password; evaluation of every course; upload Colab results |
| Monitoring | **site visitors** (device, system, browser, country and provider from an offline GeoIP database, busiest hours), **activity log**, support inbox (with password reset) |
| Data vault | everything about every person (own password, 20-minute timeout, every view logged) |
| Danger zone | scheduled deletion of chosen data or the whole site: typed sentence → choice → 10-second warning → security code → 3 h / 24 h waiting period that can be cancelled |

| Student home | Practice | Exams |
|---|---|---|
| ![](docs/screenshots/10_student_home.jpg) | ![](docs/screenshots/14_practice.jpg) | ![](docs/screenshots/17_exams.jpg) |
| **My files** | **Rafiq** | **Arabic** |
| ![](docs/screenshots/27_myfiles.jpg) | ![](docs/screenshots/60_assistant.jpg) | ![](docs/screenshots/61_assistant_ar.jpg) |
| **Admin home** | **Data dashboard** | **Site visitors** |
| ![](docs/screenshots/30_overview.jpg) | ![](docs/screenshots/31_dashboard.jpg) | ![](docs/screenshots/42_visitors.jpg) |
| **Exam management (420 questions)** | **Content** | **Dark mode / phone** |
| ![](docs/screenshots/38_exams_manage.jpg) | ![](docs/screenshots/32_admin_content.jpg) | ![](docs/screenshots/53_dark.jpg) |

## 5. Workflows

| Student | Doctor |
|---|---|
| ![](docs/screenshots/wf_student.png) | ![](docs/screenshots/wf_doctor.png) |
| **Administrator** | **Exam life cycle** |
| ![](docs/screenshots/wf_admin.png) | ![](docs/screenshots/wf_exam.png) |

How Rafiq answers a message:

![](docs/screenshots/wf_assistant.png)

## 6. Architecture and technology

```
Browser (Jinja2 pages, one CSS design kit, small JS)  ──►  Flask app (app.py: routes, roles, permissions, i18n EN/AR)
                                                               │
         ┌───────────────┬───────────────┬────────────────┬────┴──────────┬───────────────────┐
     core/search     core/classifier  core/mastery    core/exams       core/assistant      core/myfiles …
   (TF-IDF, BM25,    (NB / LR topic)  (levels, study  (banks, random   (Rafiq intent        (student files)
    LSA, gate)                         next, reviews)  exams, grading)  router)
         │
   data/<CODE>/ (slides, banks, topics) · models/<CODE>/ (joblib) · logs.db (SQLite) · data/*.json (accounts, chat …)
```

| Layer | Tools |
|---|---|
| Web | Python 3, Flask, Jinja2, HTML, CSS (one design kit, RTL), JavaScript |
| Machine learning | scikit-learn, rank_bm25, joblib, fastembed (optional) |
| Documents and images | pdftotext / pypdf, Pillow, Tesseract OCR, python-docx, python-pptx, openpyxl, pandas |
| Deep learning | TensorFlow / Keras, MobileNetV2 (Google Colab) |
| Storage | SQLite (`logs.db`, imported once from the old `logs.xlsx`), JSON files, joblib models |
| Monitoring | GeoIP2Fast (offline) |
| Quality | pytest (101 automatic tests), Playwright screenshots |
| Hosting | GitHub (private) → PythonAnywhere |

## 7. How the project evolved

![evolution](docs/screenshots/evolution.png)

| Stage | Date (2026) | What changed |
|---|---|---|
| Prototypes | early Nov | demo content with TF-IDF/BM25 + classifier, experiments with local RAG models; then the real AI-course PDFs, 12 topics, first measured results |
| Design study | 9 Nov | e-learning dashboard designs compared; the "Edu" dashboard look chosen for the student home |
| **V1** | 9 Nov | the Flask app: Ask, Practice, Progress, Evaluation, Dashboard; Excel log; sign-in with a student code |
| **V2** | 9 Nov | several courses (Automotive MAM 336 from scanned PDFs with OCR), Arabic interface (RTL), dark mode, guest access, lecturer + admin merged, doctors' accounts with private codes, Google-Sheet mirror |
| Hosting | 9–11 Nov | Hugging Face Spaces (Docker became paid) → Render (needed a card) → **PythonAnywhere**; repository moved to `pikachu8240/StudyMate` |
| **V3** | 11 Nov | accounts with username + password, **exams** (bilingual banks, random timed exams, essay grading), translation, materials, support inbox, 5-try login lock |
| **V4** | 12 Nov | "Edu" design: two-panel sign-in, icon navigation, **Study Studio**, calendar, notifications, profile photo, help/FAQ |
| **V5** | 12–14 Nov | guest removed, two-step registration (university code / doctor request), chat requests and blocking, weekly report, activity log, **data vault**, **ask with a photo**, model improvement round (more tests, index expansion, leak-free threshold), final report + presentation |
| **V6** | 14 Nov | one design kit for the three sides: line icons that follow the theme, one search field, tabs, chips, empty states, micro-interactions |
| **V7** | 14 Nov | **danger zone** (scheduled, cancellable deletion), **site visitors** page |
| **V8** | 14–15 Nov | log moved from Excel to **SQLite**; **Rafiq** chat assistant (saved conversations); header menus fixed; **My files** in the Studio; analysis report, defense report and presentation |
| **Mechatronics** | 15 Nov | the seven Mechatronics courses built from the lecturer's material: 49 lectures, 2,940 bank questions, models trained and evaluated per course; repository made private |

## 8. Problems met and how they were solved

| Problem | Solution |
|---|---|
| Pages became slow: every visit rewrote the Excel file | background writer and cached reads, then **SQLite** (one row per event, indexes) |
| Paraphrased questions missed their slide (TF-IDF matches words) | index expansion with question-bank questions and student phrasings (+5.4 pts Top-1); LSA and neural methods as options |
| The threshold looked better than it was (tuned on the questions it was reported on) | tune on training questions + half of the off-topic set, report on the rest — used again for every Mechatronics course |
| Picture-only slides could not be found | OCR of slide pictures (cached), ask with a photo |
| Free hosting cannot run heavy models | Colab as the laboratory; results uploaded to the site; graceful fallbacks |
| Hosting attempts failed (Hugging Face Docker paid, Render needs a card) | PythonAnywhere free plan, updates by `git pull` |
| `git pull` blocked by the local log file | log no longer tracked; then SQLite; one-line fix documented |
| Guest access and fake doctor accounts | real accounts with university code; doctor requests approved by the admin |
| Menus crowded, users lost; icons and fields different on every page | Study Studio, one design kit, Rafiq |
| One button could delete everything | danger zone with sentence, code, countdown and a cancellable waiting period |
| The notifications menu slid under the page's course bar | header stacking order raised above every page bar |

## 9. Security and privacy
* Passwords stored only as salted one-way hashes (Werkzeug); 5 wrong tries lock an account for 15 minutes.
* Roles and per-permission checks on every route; a doctor sees only his courses and students.
* Doctor accounts approved by hand; data vault with its own password and audit of every view.
* Files served only from known folders; student files private to their owner.
* Accounts, logs, chat, uploads and secrets are **git-ignored**; the repository is private.
* Planned: CSRF tokens on every form, a new secret key, daily off-site backups (3-2-1).

## 10. Run, test and deploy
```bash
git clone https://github.com/pikachu8240/StudyMate.git && cd StudyMate
python -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                                          # http://127.0.0.1:5000
python -m pytest -q                                    # 101 automatic tests
python scripts/build_mechatronics.py "<Course Material>"   # rebuild + retrain the seven courses
```
| Environment variable | Purpose |
|---|---|
| `LECTURER_PASSWORD` | main administrator password (required online) |
| `SECRET_KEY` | signs sessions (required online) |
| `STUDYMATE_MODELS_PASSWORD` | AI-models page password (optional) |
| `STUDYMATE_TZ` | time zone, default `Africa/Cairo` |
| `BREVO_API_KEY` / `RESEND_API_KEY` / `SMTP_*` + `MAIL_FROM` | e-mail (optional) |

**Update the live site (PythonAnywhere):** `cd ~/StudyMate && git pull` → Web tab → **Reload**. Guides: [docs/DEPLOY.md](docs/DEPLOY.md) · [docs/HANDOVER.md](docs/HANDOVER.md).

## 11. Project layout
```
app.py                Flask routes (student, doctor, admin)
config.py             paths, courses, settings
core/                 search, classifier, mastery, topics, studio, exams, assistant (Rafiq), myfiles, logger (SQLite),
                      visitors, vault, wipe (danger zone), i18n (EN/AR), icons, chat, notify, badges …
templates/ static/    pages, CSS design kit, JavaScript
data/<CODE>/          lectures, question-bank sources, passages, topics, labelled questions, exam bank, tests
models/<CODE>/        trained classifier, search index, threshold
static/reports/       metrics, confusion matrices, charts
scripts/              build_mechatronics.py, write_training_report.py, build_passages.py, train.py, evaluate.py
notebooks/            Colab notebooks (search models, image CNN, site test)
tests/                101 pytest tests
docs/                 TRAINING_RESULTS.md, reports, deployment guides, screenshots, workflow diagrams
```

## 12. Limitations and future work
**Limitations** — search matches words (paraphrases with no shared words are hard; formula-heavy slides such as Robotics score lower) ·
the bank questions are written by the course team, real student questions may be harder · the image CNN needs more pictures ·
Rafiq layer 1 understands page requests, not free conversation · free hosting limits memory and outgoing connections.

**Future work** — Rafiq layer 2 with a free language model (Groq / Gemini) answering only from retrieved slides with sources ·
CSRF tokens, secret rotation and backups · import the official student list (code, name, national ID) · LTI 1.3 to open StudyMate inside Moodle and
university single sign-on · PostgreSQL, own domain and a phone app (PWA) · neural search as default and monthly retraining on real questions ·
a licence per faculty.

## 13. Documents delivered with the project
| Document | |
|---|---|
| [docs/TRAINING_RESULTS.md](docs/TRAINING_RESULTS.md) | data, training method, results and every confusion matrix of the seven courses |
| `docs/StudyMate_Final_Report.pdf` | the academic report (AI course) |
| [docs/defense/StudyMate_Report_EN.pdf](docs/defense/StudyMate_Report_EN.pdf) · [StudyMate_Report_AR.pdf](docs/defense/StudyMate_Report_AR.pdf) | the defense reports (English / Arabic, 15 Nov 2026): every feature, workflows, models, evolution, references |
| [docs/defense/StudyMate_Presentation.pptx](docs/defense/StudyMate_Presentation.pptx) (also `.pdf`) | the 28-slide presentation with speaker notes |
| [docs/DEPLOY.md](docs/DEPLOY.md), [docs/HANDOVER.md](docs/HANDOVER.md), [docs/USER_TEST.md](docs/USER_TEST.md) | hosting, hand-over and the real-user test protocol |
