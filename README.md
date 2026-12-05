# Masar · مسار — AI Course Study Assistant (formerly StudyMate)

<img src="static/img/masar_logo.svg" alt="Masar" width="300">

**AI Laboratory · Project 1E (Course Study Assistant)** · Benha University, Faculty of Engineering — Mechatronics, Systems and AI Automation Program
**Author and owner:** Ahmed Esam Yahia (Ahmed Hallawa, [pikachu8240](https://github.com/pikachu8240)) · © 2026, all rights reserved — see [LICENSE](LICENSE) · **Live site:** <https://ahmedhallawa.pythonanywhere.com> · **Code:** <https://github.com/pikachu8240/StudyMate> (private)

**Masar** (*“path”* — *your path to the exam*; the project was called StudyMate until 16 Nov 2026) answers a student's question **only from the lecture slides of his course**, always shows the **lecture and slide** it used, and says
**"Not found in the course"** instead of inventing an answer. Around that core it is a complete study site for three kinds of users — **students**,
**doctors** and **administrators** — in **English and Arabic**, light and dark mode, on computers and phones.

| Ask: answer only from the slides | Not found in the course | Study Studio |
|---|---|---|
| 23:58 | **Rafiq care module** (`core/care.py`): classifies what a student writes (EN / Arabic / Franco, no model needed). A clear excuse (sickness + a missed exam/lecture) is sent to the course doctor inside Chat as "Rafiq, on behalf of the student" with a notification, and the doctor replies in the same conversation; vague messages get one clarifying question. Crisis wording alerts the admin and the course doctors at once and answers the student with the hotline (editable in the new `/care` page). New `contact_doctor` agent tool, case log with "mark handled". Settings tab bar now stays on one line. |
| ![ask](docs/screenshots/11_ask_found.jpg) | ![nf](docs/screenshots/12_ask_notfound.jpg) | ![studio](docs/screenshots/16_studio.jpg) |

---

## Contents
1. [The problem and the idea](#1-the-problem-and-the-idea)
2. [The data: five Mechatronics courses](#2-the-data-five-mechatronics-courses)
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
14. [Ownership and licence](#ownership-and-licence)
15. [Change log (date and time of every change)](#14-change-log)

---

## 1. The problem and the idea

* Before an exam, students do not know which topics they really understand.
* General chatbots answer from the open internet: fluent, confident, and often outside the course or simply wrong.
* Hundreds of PDF slides are hard to search; a keyword search fails when the student uses other words.
* The lecturer cannot see what students ask or where they are weak.

The project sheet (Project 1E) asks for a tutor that **answers only from the slides with the source**, **detects the topic** of each question,
gives **practice with hints**, **tracks the level per topic**, **suggests what to study next**, and **says "Not found"** instead of inventing.
StudyMate does all of that with small, explainable models that run on free hosting, and adds everything a real course needs around it.

## 2. The data: five Mechatronics courses

The site runs on **5 courses** of the Mechatronics program (material version v7, 16 Nov 2026; trimmed from 20 on 22 Nov 2026 to keep the site light and leave room for improvements). Each course has 7 lectures (15 slides each, as PDF **and** as a
structured file with every slide's title, bullets, note and equations) and a question bank of **420 questions** (37 multiple-choice + 23 true/false per lecture)
with the correct answer and a short explanation.

| Code | Course | العربية | Lectures | Slides | Bank questions |
|---|---|---|---|---|---|
| CTRL | Control Systems Engineering | هندسة نظم التحكم | 7 | 105 | 420 |
| ROBO | Robotics Engineering | هندسة الروبوتات | 7 | 105 | 420 |
| EPLC | Embedded Systems and PLC Automation | النظم المدمجة وأتمتة المتحكمات المنطقية المبرمجة | 7 | 105 | 420 |
| CIRC | Electric Circuits | الدوائر الكهربية | 7 | 105 | 420 |
| DLOG | Digital Logic Design | التصميم المنطقي الرقمي | 7 | 105 | 420 |
| | **Total** | | **35** | **525** | **2,100** |

The official course-code list holds these 5 codes, names and results. The 15 other courses were removed from the site on 22 Nov 2026 (they stay in the git history before that commit).

Everything the models were trained and tested on is in the repository:

| File | Content |
|---|---|
| `data/<CODE>/lectures/*.pdf` | the lecture slides |
| `data/<CODE>/lecture_json/*.json` | the same slides as structured text (title, bullets, note, equations) — extra training text |
| `data/<CODE>/question_variants.csv` | training questions attached to their best slide (search index expansion) |
| `data/<CODE>/question_bank_source/*.pdf` | the original question banks (questions only, and questions with answers) |
| `data/<CODE>/questions_labeled.csv` | the 420 questions labelled with their lecture, each marked **train** or **test** |
| `data/<CODE>/passages.csv` | one row per slide: the text the search answers from |
| `data/<CODE>/topics.csv` | one topic per lecture, English and Arabic names, prerequisites |
| `data/<CODE>/exams/bank.json` | the exam bank (420 questions with correct answers) |
| `data/<CODE>/question_bank.csv` | practice questions with two hints each |
| `data/<CODE>/offtopic_test.csv` | 40 questions outside the course (English + Arabic) that must be refused |
| `models/<CODE>/` | trained topic classifier, search index, tuned "Not found" threshold |
| `static/reports/<CODE>/` | metrics (JSON), confusion matrices, F1 per lecture |

The whole build is one script: `python scripts/build_mechatronics.py "<Course Material folder>"`: it writes the metrics and confusion matrices into `static/reports/<CODE>/`.

> **The original course.** The project was first built and evaluated on the *Artificial Intelligence* course (7 lectures, 200 slide passages,
> 466 hand-written labelled questions). That course is kept in `data/AI` for the automatic tests and the November report, and hidden from the site.

## 3. AI models and results

| Component | Method | Where |
|---|---|---|
| Slide search | **TF-IDF + cosine similarity** (default), **BM25**, **LSA** (TruncatedSVD), **Hybrid**, optional neural embeddings (fastembed) | `core/search.py` |
| "Not found" gate | best similarity ≥ θ **and** ≥ c of the question's words exist in the course (typos tolerated); θ and c tuned by grid search on training data only | `core/search.py` |
| Topic classifier | TF-IDF (word 1–2-grams + character 3–5-grams) → **Multinomial Naive Bayes** / **Logistic Regression** / **soft-vote ensemble**, chosen by 5-fold CV on training questions | `core/classifier.py` |
| Topic re-ranking | slide score × (1 + w · P(topic)) | `core/search.py` |
| Mastery model | m ← m + 0.35 (outcome − m); outcome 1 / 0.7 / 0.4 / 0 for no hint / one / two hints / wrong; red < 0.40 ≤ amber < 0.70 ≤ green | `core/mastery.py` |
| Study next + spaced review | weakest topic whose prerequisites are green; reviews after 1, 3, 7 days | `core/topics.py`, `app.py` |
| Arabic questions | course-term glossary → English slide terms | `core/search.py` |
| Images | OCR (Tesseract) for picture-only slides and photo questions; **image model = CNN (MobileNetV2 transfer learning) + OCR text model**, fused — 90.0 % lecture / 93.6 % course on unseen slide photos | `core/photoq.py`, `core/photorouter.py`, `scripts/train_image_model.py`, `notebooks/` |
| Exam grading | answer key for MCQ / true-false; essays by text similarity + keywords (full / half / zero) | `core/exams.py` |
| Study Studio | extractive summary, key terms, definitions, flash cards, cloze quiz, mind map — built from the slides, nothing invented | `core/studio.py` |
| Chat assistant **Rafiq** | intent router (English / Arabic / Franco), permission filter, falls back to slide search | `core/assistant.py` |
| **Rafiq layer 1 — care & intent model** | TF-IDF (word 1–2 + char 2–5-grams) → logistic regression, 16 classes, trained on **247,447 messages (179,375 real from 12 public datasets + 57,423 spelling variants of real messages**: Kaggle mental health, GoEmotions, EmoTone-AR, CairoDep, MASSIVE, ASTD, Egyptian disorders, Arabic suicide/depression, the team CSV). Test accuracy **76.2 %**, macro-F1 0.801, 82.2 % when layer 1 acts alone; the train-test gap is down to 0.10; Franco and glued words ("اناتعبان") understood. Acts with no LLM: reminders (+ e-mail), exam date → asks the time, message to the doctor, new exam on the Exams page, study plan + calendar, concept → course + lecture link. Analysis: `docs/CARE_MODEL.md` | `core/rafiq_nlu.py`, `core/franco.py`, `scripts/build_real_corpus.py` |
| **Care space** (`/wellbeing`, student tab "Care") + **care dashboard** (`/care`, admin with the care permission) | the student writes a private, detailed chat with Rafiq (layer 0 care rules → layer-1 model → comforting reply; study stress stays a plain chat; a crisis alerts the care admin and course doctors at once; three heavy messages in a day flag the care team once, with the name only). The student can **book a one-hour session with the counsellor** from a calendar (Sunday-Thursday, 09:00-14:00 by default, one student per slot, max 2 upcoming, added to the student's calendar). The care admin sees counts (students who wrote in 7 / 30 days, urgent, emotional / academic / health, booked, done), today's / upcoming / past sessions with the student's own words, category and course level, private notes, done / no-show / cancel, and edits the working hours | `core/wellbeing.py`, `templates/wellbeing.html`, `templates/care.html` |
| **Competition package** | proposal against the judging criteria, 5-minute video script, demo accounts, offline safety evaluation | `docs/COMPETITION_PROPOSAL.md`, `docs/VIDEO_SCRIPT.md`, `scripts/seed_demo.py`, `scripts/evaluate_guards.py` |
| **Rafiq layer 2 — AI agent** | an LLM agent (any provider the admin chooses) that plans, calls Masar's own functions as tools, observes and re-plans (max 6 steps). Three agents: **Tutor** (answers only from slides with lecture · slide, quizzes, grades, slide photos), **Planner** (exam date + levels → study plan, calendar sessions, diagnostic quiz, re-plan after results), **Monitor** (doctor: students falling behind, reminders sent only after approval). Guard: no slide source → "Not found in the course"; another student's data → refused before any tool; photo confidence < 70 % → asks for a clearer photo. Falls back to layer 1 on any problem | `agent/` |
| My files | per-student index over his own notes + topic tagging with the course classifier | `core/myfiles.py` |

### 3.1 Results on the five Mechatronics courses
84 held-out bank questions per course (20 %, never used in training, tuning or model choice). Full tables and every confusion matrix are in the technical report ([docs/Masar_Report_V2.pdf](docs/Masar_Report_V2.pdf), Chapters 6–9 and Appendix A) and in `static/reports/`.

**What changed in this round (16 Nov):** the structured slide files are added to the training text (one row per slide and per bullet), a soft-vote **ensemble** of NB + LR joins
the candidates, the kept model is chosen by **5-fold CV on the training questions only**, and the search index is **expanded with the training questions**
(each attached to the best slide of its own lecture) with a cross-fitted "Not found" threshold. Mean accuracy of the kept model **84.0 % → 87.7%**,
search Top-1 **79.9%**, Top-3 **90.1%**, off-topic refused **386 / 400**.

| Course | NB acc. | LR acc. | Ensemble acc. | Kept model (chosen on train CV) | Search Top-1 / Top-3 | Off-topic refused |
|---|---|---|---|---|---|---|
| CTRL | 88.1% | 86.9% | 86.9% | **86.9%** (Ensemble) | 77.4% / 88.1% | 16 / 20 |
| ROBO | 77.4% | 78.6% | 77.4% | **78.6%** (LR) | 71.4% / 85.7% | 20 / 20 |
| EPLC | 89.3% | 83.3% | 89.3% | **83.3%** (LR) | 77.4% / 86.9% | 18 / 20 |
| CIRC | 96.4% | 92.9% | 96.4% | **96.4%** (Ensemble) | 83.3% / 91.7% | 20 / 20 |
| DLOG | 96.4% | 92.9% | 92.9% | **92.9%** (Ensemble) | 79.8% / 92.9% | 19 / 20 |
| **Mean** | 89.5% | 86.9% | 88.6% | **87.6%** | 77.9% / 89.1% | |

![summary](static/reports/mechatronics_summary.png)

| CTRL · kept model | ROBO | CIRC |
|---|---|---|
| ![](static/reports/CTRL/confusion_matrix_ens.png) | ![](static/reports/ROBO/confusion_matrix_logreg.png) | ![](static/reports/CIRC/confusion_matrix_ens.png) |

Chance level with 7 lectures is 14.3 %. Search counts a question as correct when the slide shown comes from the question's lecture; refused course
questions count as wrong. Choosing the model on training CV is stricter than before (it sometimes keeps a model that is not the best on the test set, e.g. ROBO) but it is the honest choice.

### 3.1b Image model — which course and lecture is a slide photo from? (CNN + OCR)
2,100 slides rendered as images; 1,478 train · 202 validation · **420 test slides as phone-like photos** (tilt, crop, light, blur, JPEG).

| Model | Course (20 classes) | Lecture (140 classes) |
|---|---|---|
| November: CNN only, AI course (7 lectures, 250 pictures) | — | 26% |
| CNN only (MobileNetV2 transfer learning) | 19.8% | 4.5% |
| OCR + text model | 93.8% | 89.8% |
| CNN + OCR combined (w = 0.1) — **used** | 93.6% | 90.0% |

* **CNN:** MobileNetV2 with ImageNet weights (transfer learning) → softmax head, trained on clean + augmented photos. Every slide shares one template, so the picture alone shows only layout and figures — that is why the CNN alone stays low.
* **OCR + text:** Tesseract → TF-IDF (words + letters) → P(course) × P(lecture | course), trained on the training slides and the question banks.
* **Fusion:** log p = log p_text + 0.1 · log p_CNN (weight chosen on the validation photos). From **26 %** (November, CNN only, 7 lectures) to **90.0%** on 140 lectures.
* **On the site:** after "Ask with a photo" reads the picture, the text half says which course and lecture it comes from and offers to switch course. Script `scripts/train_image_model.py`, Colab `notebooks/StudyMate_Image_Model_v2.ipynb`, results on the AI-models page.

| Accuracy | Combined model (course) |
|---|---|
| ![](static/reports/image_model/accuracy.png) | ![](static/reports/image_model/confusion_course_combined.png) |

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
| **Ask** | question in English, Arabic or as a **photo** (OCR; the image model also says which course and lecture the picture is from and offers to switch) → detected topic + confidence, a quick answer built only from the retrieved slides, the 3 best slides with lecture · slide and the slide image; "was this helpful?"; save the question |
| **Not found** | off-topic questions are refused with a clear message |
| **Practice** | questions per topic with two hints; every answer updates the topic level |
| **Progress** | every topic red / amber / green; "study next" with the reason; spaced reviews |
| **Study plan** | day-by-day plan from the weak topics |
| **Exam countdown** | the student sets the date of his exam (per course) → days left on the home page and the plan page; every topic below 80 % is spread over the days left and the day before the exam is a full review (falls back to the exam the doctor scheduled) |
| **Study Studio** | per lecture: flash cards, quiz, mind map, summary, key terms, videos, exams, progress, course files, ask with a photo; when the slides give fewer than 10 quiz questions the quiz is topped up from the course's question bank |
| **My files** | upload own notes / summaries / slides (PDF, Word, PowerPoint, text, photos) — after choosing, the files are listed with **Read** and **Remove** buttons → summary, terms, cards, quiz, mind map, search inside them, and notes: topics not covered, weak topics present in the files with pages to read, which lecture each file follows |
| **Exams** | choose the number of questions → random questions, timer = sum of their minutes, autosave and resume, automatic grading, result with mistakes; **when the time is over the exam closes by itself** (the page locks, saves and hands in; the clock counts to a fixed moment so a hidden tab cannot slow it; on any other page a bar shows the time left and hands the exam in at zero; reopening an expired exam grades what was saved) |
| **Backups** (every person) | archive icon in the top bar → backup page: a copy of his own data made every day he visits (last 7 kept), "make a copy now", download any copy, and a full copy with his uploaded files |
| **My courses** | 5 course cards with a search box, a clear Add / Added control and a count of the chosen courses |
| **Rafiq** (assistant) | round button on every page: "I need exams" / «عايز امتحانات» / "3ayez emtehan" → answer + button to the page; course questions go to the search; conversation saved |
| **Rafiq layer 2** (when the admin switches it on) | goals and course questions in English, Arabic or Franco: "I have the Control exam in 5 days, help me study" → step cards (checking your levels, building your plan, adding sessions to your calendar, preparing a quiz) → plan + calendar sessions + diagnostic quiz; "1A 2C 3B…" → graded, levels updated, slide of each mistake, plan revised; 📷 photo of a slide → lecture recognised, explained with sources, summary / flash cards; the student's own study sessions appear on the calendar (green dot) |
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
| AI models page | second password; **how the models work**, the training results of the course (NB / LR / ensemble, CV, three confusion matrices, F1 per lecture, search), the **image model** results and confusion matrices, automatic evaluation, Colab notebooks and results upload |
| Monitoring | **site visitors** (device, system, browser, country and provider from an offline GeoIP database, busiest hours; latest visits **10 per page with numbered pages**, page 1 refreshes itself every 20 s), **activity log**, support inbox (with password reset) |
| **AI models** (`/ai-models`) | choose the model behind Rafiq layer 2 from 21 providers (Gemini, Claude, GPT, DeepSeek, Groq, OpenRouter with hundreds of models, Mistral, xAI, Cerebras, Together, Fireworks, SambaNova, NVIDIA, Hugging Face, GitHub Models, Cohere, Qwen, Kimi, GLM, Ollama, or any OpenAI-compatible address), paste the API key, **Save and verify** (the live model list is read from the provider and one test call is made: "Confirmed" or the exact reason — wrong key, quota used up, blocked by the host, wrong model); once confirmed Rafiq uses it at once. On/off switch, answers per user per day, monthly token budget, max steps. **Usage dashboard**: calls and success rate, tokens in/out, total and average time, cost (from the price per million tokens the admin enters — 0 for a free key, or the paid price to see what the same use would cost), budget left, tokens / requests left as the provider reports them, credit left (OpenRouter, DeepSeek), tokens per day, per model, top users, errors, latest calls and every agent step. Keys are kept only in `secrets/` (outside git and the backups) and never shown again |
| **Rafiq conversations** | every message anyone sends to Rafiq and its answer, kept permanently (the user's "new chat" only clears his window): people list, full conversations, most asked requests, messages Rafiq did not understand, Excel export — `/rafiq-log` |
| Data vault | everything about every person (own password, 20-minute timeout, every view logged) |
| **Site backups** | backup page (archive icon): copies of everything not in git, made daily and on demand; download, delete, put back (with the admin password) |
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
| Quality | pytest (157 automatic tests), Playwright screenshots |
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
| **V9** | 16 Nov | exam countdown, exams close themselves at time-up, studio quiz topped up from the bank, daily backups for the site and every user |
| **V10** | 16 Nov | **20 courses** (140 lectures, 2,100 slides, 8,400 questions), stronger models (slide files, ensemble, index expansion: 87.7 % / search Top-3 90.1 %), **image model CNN + OCR (90.0 % of 140 lectures)**, Rafiq conversations page, visitors paging, new course cards and upload buttons, dark-mode fixes, licence and authorship |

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
* **Backups:** a daily site copy (activity log via SQLite's backup API, accounts, chats, attempts, student files …; last 7 daily + 5 hand-made kept) and a daily personal copy for every person; the main admin can download or put back a site copy (admin password, a safety copy is made first). Keep a weekly copy off the server (download → Google Drive).
* Planned: CSRF tokens on every form, a new secret key.

## 10. Run, test and deploy
```bash
git clone https://github.com/pikachu8240/StudyMate.git && cd StudyMate
python -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                                          # http://127.0.0.1:5000
python -m pytest -q                                    # 233 automatic tests (113 site + 44 Rafiq layer 2)
python scripts/test_llm_hosting.py                     # which AI providers this server can reach
python scripts/evaluate_agent.py                       # Rafiq layer 2 on the real model -> docs/AGENT_EVAL.md
python scripts/build_mechatronics.py "<Course Material>"   # rebuild + retrain the twenty courses
python scripts/train_image_model.py                         # image model (CNN + OCR)
```
| Environment variable | Purpose |
|---|---|
| `MASAR_LICENSE_KEY` | the owner's licence key (or the file `secrets/licence.key`); without it the site shows only the licence page |
| `LECTURER_PASSWORD` | main administrator password (required online) |
| `SECRET_KEY` | signs sessions (required online) |
| `STUDYMATE_MODELS_PASSWORD` | AI-models page password (optional) |
| `STUDYMATE_TZ` | time zone, default `Africa/Cairo` |
| `BREVO_API_KEY` / `RESEND_API_KEY` / `SMTP_*` + `MAIL_FROM` | e-mail (optional) |
| `RAFIQ_KEY_<PROVIDER>` (e.g. `RAFIQ_KEY_GEMINI`) | optional: an AI key kept in the WSGI file instead of the AI models page (wins over the saved key) |

**Update the live site (PythonAnywhere):** `cd ~/StudyMate && git pull` → Web tab → **Reload**..

## 11. Project layout
```
app.py                Flask routes (student, doctor, admin)
config.py             paths, courses, settings
agent/                Rafiq layer 2: providers, settings (keys in secrets/), llm client, usage, tools, agents, guard, memory, trace, loop
core/                 search, classifier, mastery, topics, studio, exams, assistant (Rafiq), myfiles, logger (SQLite),
                      visitors, vault, wipe (danger zone), i18n (EN/AR), icons, chat, notify, badges …
templates/ static/    pages, CSS design kit, JavaScript
data/<CODE>/          lectures, question-bank sources, passages, topics, labelled questions, exam bank, tests
models/<CODE>/        trained classifier, search index, threshold
static/reports/       metrics, confusion matrices, charts
scripts/              build_mechatronics.py, build_passages.py, train.py, train_image_model.py, evaluate.py
notebooks/            Colab notebooks (search models, image CNN, site test)
tests/                157 pytest tests (test_studymate.py, test_agent.py + agent_scenarios.json)
docs/                 Masar_Report_V2.pdf/.docx, Masar_Presentation_V2.pptx/.pdf, Masar_Demo_V2.mp4, screenshots (README figures)
```

## 12. Limitations and future work
**Limitations** — search matches words (paraphrases with no shared words are hard; formula-heavy slides such as Robotics score lower) ·
the bank questions are written by the course team, real student questions may be harder · the image CNN needs more pictures ·
Rafiq layer 2 needs an AI key and an address the free host allows (check with `scripts/test_llm_hosting.py`) · free hosting limits memory and outgoing connections · the Study Studio extracts little from some slide decks (Rafiq then summarises the slides themselves).

**Future work** —
CSRF tokens, secret rotation and backups · import the official student list (code, name, national ID) · LTI 1.3 to open StudyMate inside Moodle and
university single sign-on · PostgreSQL, own domain and a phone app (PWA) · neural search as default and monthly retraining on real questions ·
a licence per faculty.

## 13. Documents delivered with the project

| Document | Contents |
|---|---|
| [docs/Masar_Report_V2.pdf](docs/Masar_Report_V2.pdf) · [.docx](docs/Masar_Report_V2.docx) | the technical report in English (V2, 145 pages): a full Project Organization chapter (team, what each member did, phases, working rules, who presents what), problems and solutions, the history from the Flask StudyMate prototype to Masar, every function of the website explained with the responsibility of each role, the three workflows and their access rights, Rafiq, the CNN, OCR and text models with the real code explained, project organization, deployment step by step, a live security assessment (penetration test) of the deployed site, results, screenshots, references, link to the demo video |
| [docs/Masar_Presentation_V2.pptx](docs/Masar_Presentation_V2.pptx) · [.pdf](docs/Masar_Presentation_V2.pdf) | the Masar presentation (V2): 77 slides in 11 chapters with speaker notes, animations and the presenter's name on every chapter divider — the organization of the team, the idea, workflows, Rafiq, data and AI models (technical details), the application, every website function, the embedded demo video, deployment, a live security assessment of the site, the journey and next steps |
| [docs/Masar_Demo_V2.mp4](docs/Masar_Demo_V2.mp4) | demo video (V2, 10 min 5 s): Part 1 on a computer — the student, doctor and administrator workflows with captions and animated cards explaining every algorithm; Part 2 on a phone — the student in 13 steps |

## Ownership and licence

**Name and brand:** Masar (مسار), palette *Indigo Route* (indigo, violet and lilac; logo in `static/img/`).
**Licence key:** the site starts only where the owner's key is set (environment variable `MASAR_LICENSE_KEY` or the git-ignored file
`secrets/licence.key`); the code holds only a one-way hash of it (`core/licence.py`). Without it every page shows *“Unlicensed copy”*. A separate **trial key** (also stored only as a hash) lets the site start 3 times for the course teaching assistant; after the third launch it shows *“Trial finished”* until the owner gives the permanent key.

StudyMate is the work of **Ahmed Esam Yahia (Ahmed Hallawa)** — idea, design, development, data preparation, models and documents. All rights reserved.
The repository may be **read and graded** by the people the author gives it to (the course teaching assistant and examiners). Running it as a site,
copying, publishing, changing or developing it further needs the author's **written permission**, and any further development must offer him a part in it
and credit him as the original author. Full terms: [LICENSE](LICENSE) · [AUTHORS.md](AUTHORS.md) · [CITATION.cff](CITATION.cff).
Commits are authored under his GitHub account (pikachu8240). Accounts, logs, uploads and secrets are never in the repository, so a copy holds none of the site's data.

## 14. Change log

<!-- CHANGELOG:START -->

Every change pushed to GitHub, newest first — date and time in Cairo time (UTC+2). 154 changes in total.

### Saturday 05 December 2026

| Time | Change |
|---|---|
| 19:39 | **Competition video** (English, 4 min 21 s): the narration is in `docs/VIDEO_NARRATION.md`; the video itself (`Masar_Competition_Video.mp4`, 58 MB) is not in the repository on purpose, so the live site stays light |
| 19:14 | **Competition package**: `docs/COMPETITION_PROPOSAL.md` (item-by-item against the judging criteria: what we did, where it is, evidence, honest gaps), `docs/VIDEO_SCRIPT.md` (5-minute demo script), `scripts/seed_demo.py` (demo student / doctor / care-admin accounts with synthetic activity, `--remove` after judging), `scripts/evaluate_guards.py` + `docs/AGENT_GUARDS_EVAL.md` (111 labelled cases, no key needed: privacy guard 20/20, crisis rules 12/12, layer-1 actions 40/40, after-rules 6/6; the first run found 5 misses that were fixed: *"how did my friend do"*, *"هقتل نفسي"*, Franco *"msh 3ayez a3eesh"*, *"this exam will kill me"* no longer a false alarm, Franco *"3andy emte7an 10/12"*). **Care tab layer 2**: for ordinary messages with no ready-made answer Rafiq's LLM writes one short warm sentence (`agent/care_chat.py`): crisis and support are still decided by the rules and layer 1, the model cannot raise or cancel an alert, its text is filtered (no links, phone numbers, medicine, diagnosis) and capped at 20 replies per student per day. 238 tests pass |
| 03:30 | Rafiq: **"wrong answer" button** under every reply (anonymous: only the question and Rafiq's answer reach the care-model page, where the admin teaches the right class or drops it); **good-luck note** from Rafiq on the morning of an exam; **cheer notification** after an exam result of 80 % or more; ready-made message chips in Rafiq and in the Care tab. Model retrained after the label-noise filter: accuracy **76.2 %**, macro-F1 0.801, gap 0.10; docs/CARE_MODEL.md is now generated from metrics.json (`scripts/make_care_doc.py`) so no number can go stale. 236 tests pass |
| 02:30 | Rafiq layer 1 **round 5**: trained on **247,447 messages** (179,375 unique real messages from 12 public datasets, now incl. Suicide and Depression Detection and LABR; 57,423 spelling variants of real messages used for training only; 10,649 team phrases). Test accuracy **76.2 %**, macro-F1 0.801, train-test gap down from 0.18 to 0.10; false care on everyday neutral messages 1.0 % (3.0 % when forum posts with noisy 'normal' labels are included). Forum posts labelled 'normal' that talk about depression or dying were then removed from the training data. More ready-made message chips in Rafiq and in the Care tab |

### Friday 04 December 2026

| Time | Change |
|---|---|
| 23:59 | **Care space**: new student tab "Care" (`/wellbeing`) with a private chat with Rafiq and a booking calendar for the counsellor (Sunday-Thursday 09:00-14:00, one-hour sessions, one student per slot), plus a **care dashboard** on `/care` for the care admin (students who wrote, categories, today's / upcoming sessions with the problem in the student's words and the student's level in the course, private notes, working hours). Student side fixes: course menu popups are solid in glass mode, the "N actions this week" badge was removed from the student's home (the numbers stay on the admin's pages), the "show AI label" switch is admin-only. Care model link removed from the Care and AI-models pages (Settings → System only). Tests isolate care / wellbeing / reminders data; 234 tests pass |
| 23:55 | Rafiq layer 1 **round 4**: trained on **96,162 messages** (85,513 real from 10 public datasets: English 56,372 · Arabic 29,141, plus 10,649 team phrases incl. a new batch of Egyptian command phrases), test accuracy **74.8 %**, macro-F1 0.796 (larger and harder test set; learning curve still rising, train–test gap 0.18). Layer 2 can now send a message to any of the student's own doctors by course or by the doctor's username / name (`contact_doctor`). The care-model link was removed from the Care page and the AI-models page: it now lives only in **Settings → System** (admin only) |
| 20:00 | Rafiq layer 1 **round 3, real data**: trained on **63,229 messages** (56,456 from 10 real public datasets, 6,773 team phrases; 985,674 words), 16 classes (new: negative, reminder, message_doctor, off_topic), 70/12/18 split, model chosen on validation. Test accuracy **76.8 %**, macro-F1 0.814, layer 1 alone 86.1 %; confusion matrix, learning curve, per-dataset table, full dataset CSV and sample-phrase CSV. Layer 1 now acts without an LLM: reminders with e-mail, exam date then "what time?", message to the course doctor, a real exam on the Exams page, concept → course + lecture link. Care model page moved to **Settings → System** behind the AI-models password (admin only), with a "how it works" guide, more reply variants (Arabic + English, several per class), admin phrases that ignore spaces ("اناتعبان"), language Arabic / English only with Franco understood; "هنتحر" and Franco "3ayez amot" now raise the crisis alert. Back button returns to the last page (all users). 233 tests pass |

### Wednesday 02 December 2026

| Time | Change |
|---|---|
| 18:15 | Rafiq layer-1 care model **round 2**: 1,154 hand-written core messages (was 565; EN 419 / AR 447 / Franco 288) + 316 feeling words = 6,269 training/test messages, grouped 75/25 split (363 core messages held out) and a 51-message blind set. Accuracy 65.4 → **77.6 %** (macro-F1 0.784; Franco 56.8 → 71.0 %); layer 1 acts alone at 83.6 % accuracy; false care on neutral messages 5.5 → 1.1 %; crisis alert 87 % (fresh, harder test; blind 7 of 8). New general crisis rules and a guard so "I don't want to study" is never a crisis. Notebook and docs/CARE_MODEL.md updated |
| 18:05 | Rafiq **layer 1 now understands**: a trained care & intent model (TF-IDF + logistic regression, 12 classes, English/Arabic/Franco, 3,540 messages, 316 feeling words; 65% on unseen wording, 78% when it answers by itself; 91% of crisis messages alerted, 96.5% at least supported). Without an API key layer 1 comforts, celebrates and **builds a study plan + calendar** from "plan for 5 days for course X"; with layer 2 on, both work as one (layer 2 gets layer 1's reading; layer 1 is the fallback). Admin-only `/care-model` page (add/remove phrases, edit replies, retrain, confusion matrix) for the main admin and sub-admins with the new **care** permission; doctors only view cases. Colab notebook `notebooks/Rafiq_Care_Model.ipynb`, analysis in `docs/CARE_MODEL.md` |
| 17:25 | Rafiq's care replies ("I'm not well", crisis, excuse to the doctor) now answer in the language the student wrote, not the site language; checked 12 sample messages end to end |
| 17:40 | Rafiq care: sadness / anxiety / hopelessness / loneliness (not a crisis) now gets a warm reply with the counselling unit and hotline BEFORE any model (EN / Arabic / Franco), without alerting staff; layer 2 got a `wellbeing_support` tool for wording the rules miss (level crisis = the same urgent alert to admin and doctors). Autopilot: one private message per student per window across courses |
| 17:05 | Admin and chart polish: hotline form in two wide columns (names no longer cut), backup buttons the same size in one row, storage Save level with its inputs, Vault password and Danger zone moved into the vault tabs, people list scrolls with a fixed header, chart numbers show on the bar instead of a black tooltip, Back returns to the page you came from, Rafiq chat box matches its round buttons; 218 tests pass |
| 16:40 | Rafiq honesty fixes found in the live test: it can no longer state an exam date the site does not have, a new student with no answers gets "no data yet" instead of invented weak lectures, tool names and LaTeX no longer show in replies, plan steps run together to be faster; the stray test course MUL9 removed from the repository; 220 tests pass |
| 16:20 | AI-models page: the provider/model lists are always the site's own themed dropdown (the hidden browser list can no longer open), and the refresh circle, Verify-again and delete icons are centred and level with the dropdown |
| 15:55 | **Rafiq works on its own** (Track 2 agent): a daily loop watches every student, decides by written rules, nudges the student privately, and drafts a message for the doctor to approve when a human is needed; every decision is logged with what it saw, why and which tools it used (page **Rafiq at work**, `/agent-activity`); students set a **goal** (level + date) on `/goals` and Rafiq follows it; `scripts/rafiq_daily.py` for a scheduled task. |
| 14:55 | **UI polish batch**: password eyes now sit in the middle of every password box (login, profile, settings, vault…); Profile → Back goes straight to Settings; "Mark answered" box, calendar arrows, weekly-bar hover, support-inbox buttons, badge form and Tabs-and-shortcuts spacing restyled; green messages follow the theme; **glass mode now covers every page** (any panel is frosted automatically); "Delete my account" is a true red; early-warning "Run now" now drafts a reminder for **every** falling-behind student of the course (was capped at 15). |
| 01:45 | **Header hints** (the small card that explains each icon) now stay as long as the mouse is on the icon or a finger is held on it, and disappear the moment the mouse or finger leaves (no 6-second timer any more; a quick tap just does what the icon does). New colours that match both the light and the dark theme. Same for every user. |
| 01:20 | **Animations switch removed** from Settings → Appearance (turning it off used to strip every animation on the site). Everything else in Appearance is unchanged; a saved "off" from before is ignored. |
| 01:05 | **Notifications**: the list now scrolls inside the panel and nothing is cut off. **Settings lists**: oval rows, round tick boxes, oval up/down buttons with the arrows centred. **Hotline form** matches the site's oval inputs. **AI models page**: deleting a saved model removes it at once (history kept); each saved model shows a health badge (working / quota used up / key expired); the model field is now a themed dropdown with search, a refresh button that reads the provider's real list, and "Add a model"; provider list themed with search and 4 more providers plus longer model lists; open dropdowns no longer hide behind the next card; usage analytics can be filtered (period, provider), customised (show/hide cards) and exported to CSV, and the log is never erased when keys change. 210 tests pass. |
| 00:40 | **Rafiq works without a model for the simple things**: "I have an exam on 10/12" now saves the date to the calendar and the countdown straight away (`core/quick.py`), in Arabic or English, and only mixed requests ("plan my study too") go on to the agent. **Failover**: if the active AI provider fails (expired key), Rafiq retries the other verified providers. **Composer**: the box grows with the text, the camera became a file button (documents are read on the server, photos go to the agent). **Ask page** has an "Ask Rafiq" button. **Course menu**: readable (opaque popups) and an "All courses" entry. **Storage quotas** (`core/quota.py`, page `/storage`): admin sets MB per student, per doctor and for the whole site; chat and file uploads respect them. Settings rows aligned. 209 tests pass. |

### Tuesday 01 December 2026

| Time | Change |
|---|---|
| 23:55 | **Settings in tabs** (one section at a time: appearance, tabs and shortcuts with a scroll box, Rafiq, backup, account, and for the admin a System tab that now holds AI models and the Data vault); **themed dropdowns** instead of the browser's list; **AI models page in tabs** (model and key / usage / latest calls / agent steps) with scroll boxes for long tables; Rafiq conversations list scrolls. **Backup**: choose never / daily / weekly / monthly / yearly per person (the main admin's choice also rules the site copy) and delete all my backups (site copies need the admin password); the backup icon left the header. **Glass header** is now transparent. **Rafiq can e-mail**: a doctor asks, Rafiq drafts a reminder with e-mail, it is sent (in-site + e-mail if the server mailer is set up) only after Approve. New docs: AI model documentation and a scalability plan; the agent evaluation has 3 more scenarios. |
| 22:50 | **Settings page** (gear icon in the header, for students, doctors and the admin): appearance (light/dark, language, 12/24-hour clock, text size, animations, glass look, AI label), **customise the header tabs, header tools and home shortcuts** (show/hide and reorder, saved on the account, Home can't be hidden, permissions still decide what is allowed), Rafiq settings, backup and account links. The Profile page now keeps only personal details and the password. The glass button left the header; the **glass look is now real frosted glass** (see-through white panels with blur over a colourful backdrop, light and dark). |
| 22:25 | **Checked in a real browser** (student, doctor, Rafiq over HTTP with a test model): everything works. Fixed: early-warning drafts said "level None%" for students who never practised, and a second run stacked duplicate drafts. New page `/version` shows which commit is really running, to confirm a Reload took effect. |
| 22:10 | **Data fixes**: true/false questions no longer show the right answer (the "( ) True ✔ ( ) False" text is cleaned when the bank is read, the saved file is untouched); **Arabic glossaries** (90 to 107 terms each, with spelling variants) for CTRL, ROBO, EPLC, DLOG and CIRC so Arabic and Egyptian questions find the right slides. |
| 21:40 | **Rafiq settings the agent obeys** (Profile page, saved on the account, work with any AI model because they go into the prompt and the tools): Rafiq's language (auto / Egyptian / Fusha / English), answer detail, preferred study time (sessions at 09:00 or 19:00), daily study goal in minutes (sizes the plan), quiet hours (a doctor's reminder waits until they end), "remember our chat" switch, **Forget everything** button, and for doctors the early-warning sensitivity (level below % / days inactive). |
| 21:00 | **My preferences** (Profile page, per person and per device): 12/24-hour clock, text size, turn animations off, glass look, and a switch to show the "smart answer · Rafiq layer 2" label under agent answers (off by default). |
| 20:35 | **Rafiq agents work together**: the Planner now plans across ALL a student's courses (`agent/semester.py`: weakness × exam urgency, tools `get_courses_overview` / `build_semester_plan`, calendar sessions from the semester plan) and the doctor's **early-warning loop** (`agent/pipeline.py`, page `/early-warning`, tool `run_early_warning`): Monitor finds students falling behind, Planner builds each a recovery plan, a writer drafts a message, the doctor approves before anything is sent. 51 agent tests. |
| 19:40 | **My courses dashboard** (`/courses`, nav item "Courses"): every registered course on one page with level ring, strong topics, questions, accuracy, exams, weakest topics, exam countdown, last activity, a "Start here" card and an upcoming-exams list; **new Rafiq face** (button and header, blinking eyes, online dot); **glass look** switch (layers button in the header, remembered); home clock now **AM/PM**; the "smart answer · Rafiq layer 2" tag under answers removed. |
| 18:15 | **Rafiq layer 2 — AI agent** (`agent/`): Tutor / Planner / Monitor agents that plan, call Masar's own functions as 14 permission-checked tools (slide search, levels, exam date, study plan, calendar, quiz + grading, Study Studio, photo OCR + lecture recognition, class levels, reminder proposals, open page), observe and re-plan (max 6 steps); guard (slide sources, "Not found", privacy refusal, photo confidence < 70 %); step cards and photo button in the Rafiq window; doctor approves reminders before anything is sent; students' own study sessions on the calendar. New **AI models** page for the main admin: 21 providers / any OpenAI-compatible model, key saved outside git, Save and verify, on/off, limits, and a full usage dashboard (tokens, time, cost, budget and provider limits left). `scripts/test_llm_hosting.py`, `scripts/evaluate_agent.py`; 44 new tests (157 in total, all pass) |

### Saturday 21 November 2026

| Time | Change |
|---|---|
| 14:20 | Site trimmed from 20 to **5 courses** (CTRL, ROBO, EPLC, DLOG, CIRC) to make it lighter and leave room for improvements: the other 15 courses (their lectures, question banks, models and reports) and the test course MUL9 were removed; README, summary chart and one test count updated; all 113 tests pass |
| 21:32 | Added a **Security Assessment** chapter to Masar_Report_V2 (now Chapter 21; report grows to 145 pages) and a matching **Security** section to Masar_Presentation_V2 (now 77 slides): a live, non-destructive penetration test of the deployed site. Result — valid TLS 1.3, every protected page and sensitive file blocked for an anonymous visitor (breach not achieved, 0 of 16 attempts), with the missing security headers, forced-HTTPS and CSRF items flagged for hardening. Screenshots are redacted of any personal data |
| 20:20 | Version 2 of the deliverables: Masar_Presentation_V2 (77 slides, Organization chapter, presenters on the dividers, new demo video), Masar_Report_V2 (.pdf/.docx, 140 pages, expanded Project Organization chapter, smaller explained figures) and Masar_Demo_V2.mp4 (computer + phone, 10:05); added next to the previous versions |
| 16:40 | Final presentation (70 slides, 9 chapters, embedded demo video, animations; Rafiq, website functions, deployment) and technical report (157 pages: every function, Rafiq, organization, deployment, video link) |

### Friday 20 November 2026

| Time | Change |
|---|---|
| 19:35 | Licence: trial key for the teaching assistant (3 launches, then "Trial finished"); the owner's permanent key is unchanged |
| 19:20 | Repository reduced to the final deliverables: Masar_Report.pdf (English technical report), Masar_Presentation (.pptx/.pdf) and Masar_Demo.mp4; older reports, master files and guides removed; README brought up to date (history StudyMate → Masar, documents, rights) |
| 18:50 | Technical report: colour figures, coloured code and tables, conclusion, team names, logos on the cover |
| 18:30 | Demo video without the intro/outro text lines; presentation first and last slide show only the word مسار |
| 18:19 | Put the Masar presentation (36 slides), the animated demo video (Ahmed Hallawa) and the Arabic TA report (67 pages) back in the repository |
| 17:47 | Take the Masar video, presentation and second Arabic PDF out of the repository |
| 17:19 | Masar presentation, second Arabic PDF in the Masar brand and the demo video (student, doctor, admin) |

### Monday 16 November 2026

| Time | Change |
|---|---|
| 15:17 | Masar (مسار): new name, logo and Indigo Route palette across the site; licence-key gate |
| 15:07 | Twenty courses, stronger models (87.7 %), image model CNN + OCR (90 % of 140 lectures), Rafiq conversations page, visitors paging, UI fixes, licence and authorship |
| 13:15 | Put back the AI-course files the test run had rewritten (passages, index, metrics) |
| 13:15 | Exam countdown, exams close by themselves at time-up, studio quiz topped up from the question bank, daily backups for the site and every user |
| 12:47 | MAIN.md: master file of the whole project, with its Arabic illustrated PDF (docs/StudyMate_MAIN_AR.pdf) |

### Sunday 15 November 2026

| Time | Change |
|---|---|
| 20:57 | README change log: date and time only (Cairo time), the change is added before each commit |
| 20:57 | README: change log with the date and time of every change (Cairo time) |
| 20:11 | Seven Mechatronics courses with their training data, models and results; full README |
| 19:41 | My files in the Study Studio; the assistant is now called Rafiq |
| 19:21 | Header menus open above the page bars; the assistant keeps its conversation |

### Saturday 14 November 2026

| Time | Change |
|---|---|
| 20:12 | Logs move from Excel to SQLite; chat assistant (layer 1, free intent router) |
| 14:50 | Site visitors page (main admin): the 'Total site visits' card opens who visits — phone / tablet / laptop, system, browser, IP, country (inside or outside Egypt) and internet provider from the offline GeoIP2Fast database, busiest hours and the latest visits with search |
| 14:28 | Start page: no 'Please sign in' message just for opening it; the message shows only when Sign in is pressed with empty fields |
| 14:11 | Design pass over the whole site: line icons for badges, notifications and quick search; one field style (Ask, chat, support, activity log, date and link fields); readable activity log; one empty-state block; quiz answers with letters and right/wrong animation; button ripple, card lift and sliding tab background; layout fixes (calendar month, studio list, header, one back button, phone cards) |
| 13:37 | One look for the whole site: line icons instead of emoji, one search field (icon, clear button), one drop-down style, one chip/tab style for filters and tabs |
| 03:17 | Danger zone: schedule the deletion of chosen data or the whole site (sentence, choice, 10-second warning, security code, 3/24 h waiting period, cancel, closed page) |

### Friday 13 November 2026

| Time | Change |
|---|---|
| 14:49 | Data vault: entry only from the main admin's profile; person page with summary, course filter, tabs and icons; course filter on the people list |

### Thursday 12 November 2026

| Time | Change |
|---|---|
| 20:49 | Data vault (main admin only, own password): every person with his account, activity, chats and all uploaded files; Excel per person and for all; copies of photo questions kept |
| 20:30 | Ask with a photo: OCR (Tesseract, EN+AR) turns a picture of the question into text for the search and classifier |
| 20:10 | Final report PDF (docs/StudyMate_Final_Report.pdf), presentation numbers updated, old reports archived |
| 20:05 | Help page title key; ignore runtime json files |
| 20:02 | Data card: new dataset sizes; ignore slide image cache |
| 20:01 | Weekly report: even course tiles, 2x2 totals on phones |
| 19:56 | Back arrow, weekly report dashboard per course/doctor, direct Colab upload; bigger test sets, student query variants, more labelled questions, leak-free threshold tuning |
| 19:48 | Register: required university code, hints only when rule broken, mandatory doctor department shown to admin |
| 19:41 | Admin can delete registered students (one or many) with all their data |
| 18:57 | Register steps (student/doctor), doctor requests, chat requests + block, no guest, select-all perms, badge creator, editable threshold |
| 18:40 | Saved questions, study plan, announcements, weekly report and admin activity log |
| 11:53 | Move the privacy/who-can-sign-in note from the login page to Help |
| 11:35 | Clear message when the password is left empty on sign-in |
| 11:19 | Simpler login page and responsive layout for phone, tablet and laptop |
| 11:08 | Balanced admin/doctor home like the student home, centred menu in the bar for everyone |
| 11:04 | Read ticks in chat, doctor username, registered users list to make admins |
| 10:57 | Consistency pass: opaque sticky bar, styled file pickers, no chat suggestions, cleaner staff chip, login polish |
| 10:49 | Auto-pick best search model, chat files + close chat, one-row top bar, remove language tooltip and exam count |
| 10:42 | Admins tab with name/username/password/permissions, tabs stay in the Content page, trio cards on admin home |
| 10:28 | Login page fits the window; cache CSS/JS for a week with a version stamp |
| 10:22 | Staff UI: calendar in the right column, only Support inbox button, themed language menu, Exams/Badges/Doctors as Content tabs (no numbers), course menu on Data page; remove stray test course data/MUL9 |
| 10:16 | Slide results: drop repeated header/footer, slide pictures, structured text, best sentence with show more, grouping and quick answer |
| 10:06 | Admin bar: search replaces Badges, language dropdown, calendar only on home as a large card, separate Admins card |
| 09:54 | Limit the Calm Academic design to the top bar only |
| 09:53 | Calm Academic look site-wide: Inter type, labelled pill nav with SVG icons, search pill, softer cards and buttons |
| 09:36 | Keep the hidden models page out of the quick search |
| 09:36 | Top-bar quick search, remove students icon from the bar, remove doctors/students export links and the dice icon |
| 09:29 | True/false detection, question-type counts, upload progress bar, new login page, confusion matrix for automatic evaluation, admins card, message buttons |
| 09:08 | Read text inside slide pictures (OCR), import Colab notebook results on the models page, improvement advice |
| 02:44 | Doctor insights: unanswered questions, spaced-repetition reviews, students who need attention (daily notice + remind) |
| 02:33 | Report: formal text-only cover, abstract, detailed contents, conclusion, appendices and references |
| 02:25 | Professional project report (English for submission, Arabic copy) with screenshots, workflows and permissions |
| 02:07 | Add Arabic project report (PDF) |
| 02:05 | README with screenshots, DEPLOY and HANDOVER guides |
| 02:02 | Optional free neural search method (fastembed, graceful fallback to Hybrid) |
| 01:59 | Studio: remove slide deck, unify tile icons; course dropdown with icons (title only); floating Help on every page (public read, staff-only add) |
| 01:54 | Add Colab notebooks: search-model training/evaluation and lecture-image recognition (with executed outputs) |
| 01:45 | Slate-blue palette, auto-evaluation of search models, questions follow-up, videos in Studio, live clock; stop tracking logs.xlsx |
| 01:18 | Studio shelf (quiz, mind map, slide deck + exams/progress/materials), slide preview, Help page with editable FAQ, My courses in nav, hidden password-protected AI models page, remove home tiles |
| 00:34 | Studio: tidy mind map, stacked listen notes with EN/AR voice, practice merged into quiz, Exams/Progress/Materials moved into Studio hub |
| 00:23 | Ready exam option, search-method explanations, Cairo date, remove all courses, delete account with password |
| 00:13 | Study Studio: one student tab with a summary report, flashcards, quick quiz, terms table (+Excel), concept map, infographic, revision slides (+PPTX) and read-aloud, all built from the lecture slides |

### Wednesday 11 November 2026

| Time | Change |
|---|---|
| 23:51 | Opening the site link from outside (typed address, bookmark, shared link) always asks for a sign-in |
| 23:43 | Exams: "delete the question bank" moved from the Questions tab to Settings |
| 23:41 | Chat: direct messages on the site (by username), doctor/student Message button opens a chat, unread badge and notification |
| 23:37 | Remove "My account" tab from the Content page (password lives in the profile) |
| 23:32 | Header exit button reads "Exit" followed by the signed-in name |
| 23:20 | Course picker on the Content and Exams pages (admin and doctors) |
| 23:17 | Exam settings reduced to two times: multiple choice and true/false (2-option questions); essay settings removed from the page |
| 23:15 | Exam-finished notifications no longer open the student's attempt (privacy) |
| 23:11 | Content page restructured into Lectures / Courses / Maintenance / Account tabs (admin and doctors) |
| 23:07 | Exams page adapts to the uploaded questions: no essay chip, essay settings only when essay questions exist |
| 23:04 | Home shortcut tiles (admin/doctor and student) in a single row on every screen size |
| 23:01 | Exams page restructured into Questions / Settings / Results tabs (admin and doctors) |
| 22:58 | Evaluation page is for the main admin only (hidden from doctors) |
| 22:43 | Course codes list: uploaded courses fill in names, new courses join the list, import button |
| 22:37 | Main admin can change own password from the profile; no support button for the admin |
| 22:28 | Admin/doctor badges page, custom badges with notifications, purge-logs on course delete |
| 22:14 | Delete any course (even AI / all of them); course-code dropdown fed by an Excel list the admin uploads; no-courses page |
| 22:05 | Badges (25, days/streak/questions/practice/topics/exams/habits) with page, nav icon and bell notices; mistakes review mode; roomier header |
| 21:43 | Remove the footer line everywhere and the main-admin password note from the profile page |
| 21:37 | Eye button on every password field; generated password fills the fields (shown) instead of a separate line |
| 21:34 | Admin password reset from the support inbox (shown once, works at once, unlocks); icon tooltips on hover |
| 21:28 | Nav icons: click shows an animated tooltip (name + what it does), AR/EN |
| 21:24 | Forgot password: strong random password e-mailed with the login-details template (Brevo/Resend/SMTP), saved only after sending |
| 21:14 | Strong password generator (trigram language model + secrets) on register and profile pages |
| 21:07 | Login: 5 tries per account with support pop-up (EN/AR); support icon + message form; admin support inbox |
| 20:54 | Semantic search (LSA) and hybrid TF-IDF+LSA, selectable on Ask page and compared in Evaluation |
| 18:12 | Remove the course drop-down from the top bar; students switch course with chips on their home page |
| 18:01 | Add calendar with exam scheduling, notifications bell, profile page with photo, doctors and courses pages; reorder admin cards |
| 17:39 | Remove page lag: async visit logging, cached Excel reads, faster fade-in, no hover-expanding nav, no web-font import |
| 17:24 | Admin/doctor home page: doctors, students, traffic, courses (doctor: courses, students, exams, questions); students card shows per-course breakdown |
| 17:11 | Admin/doctor: delete several lectures (or all) of a course in one step |
| 17:08 | Doctors sheet section: English only (table headers, title, notes) |
| 17:02 | Edu theme: light dashboard UI, capsule icon nav, new student home (activity chart, profile ring, week calendar, study plan) |
| 16:52 | Students choose their courses; each doctor sees only his own students; site-wide UI polish |
| 16:42 | Student home dashboard, UI polish, exams: live language, essay similarity grading, results history |
| 16:28 | Fix the new exam parser test |
| 16:28 | Exams: ignore PDF headers/footers, accept an answer-key-only file |
| 16:13 | Accounts (username/password, register, forgot, remember me), exams, Arabic translation, materials, admin exports |
| 15:58 | Admin: hide Google Sheet connection card until key file or SHEET_SYNC=1 |

### Tuesday 10 November 2026

| Time | Change |
|---|---|
| 00:50 | Doctors: random password, own password change, private Google Sheet sync (admin only) |

### Monday 09 November 2026

| Time | Change |
|---|---|
| 19:45 | Data card: glossary count |
| 19:41 | README and presentation outline: final version |
| 19:37 | Start page: type directly in the course field to search |
| 19:30 | Start page: course picker is a searchable drop-down |
| 19:25 | Doctor accounts with private codes, per-doctor courses and data, course search drop-down |
| 19:19 | Remove course name next to the site name in the header |
| 19:07 | Merge Lecturer and Admin into one Admin area; hide student pages while in Admin |
| 18:57 | Admin: upload several lecture PDFs at once |
| 17:32 | Admin: delete lecture / delete course; search-method hint on the Ask page |
| 17:06 | Add Automotive Engineering course, guest mode, lecturer-only evaluation, admin help |
| 16:42 | Reset logs.xlsx (empty, with the course column) |
| 16:42 | Arabic/English interface, dark mode, multi-course support |
| 16:10 | StudyMate: course study assistant (Flask) + Render deploy config |

<!-- CHANGELOG:END -->
