# Masar · مسار (formerly StudyMate) — MAIN (master file of the whole project)

> **Course Study Assistant — AI Lab Project 1E** · Benha University, Faculty of Engineering, Mechatronics · Ahmed Hallawa (Ahmed Esam Yahia) — owner, © 2026 all rights reserved (LICENSE)
> Live site: https://ahmedhallawa.pythonanywhere.com · Code: https://github.com/pikachu8240/StudyMate (private, branch `main`)
> Defended on 15 Nov 2026. This file is the single overview of everything in the project: idea, data, models, every feature, how it evolved from the first plain Flask page to the last change, problems, open items and the full change log.
> The Arabic illustrated version of this file is `docs/StudyMate_MAIN_AR.pdf`.

**Last updated:** 2026-11-20 18:19 (Africa/Cairo)

---

## Contents
1. Project overview
2. Chats index
3. The data (seven Mechatronics courses + the original AI course)
4. AI models and results
5. Features — student
6. Features — doctor
7. Features — main administrator and sub-administrators
8. Rafiq, the chat assistant
9. Design system and interface
10. Architecture, storage and technology
11. Security and privacy
12. How the project evolved (V0 → Mechatronics)
13. Problems met and how they were solved
14. Run, test, deploy and update
15. Project layout
16. Documents delivered
17. Open items and ideas (not done yet)
18. Global change log (every commit, Cairo time)

---

## 1. Project overview

**The problem.** Before an exam, students do not know which topics they really understand; general chatbots answer from the open internet (fluent, confident, often outside the course or wrong); hundreds of PDF slides are hard to search; the lecturer cannot see what students ask or where they are weak.

**The project sheet (1E) asks for** a tutor that answers **only from the slides, with the source** (lecture · slide), **detects the topic** of each question, gives **practice with hints**, **tracks the level per topic**, **suggests what to study next**, and **says "Not found"** instead of inventing.

**What StudyMate is.** A bilingual (Arabic / English, RTL) Flask web site with three sides — **student**, **doctor**, **main administrator** (+ sub-administrators with chosen permissions) — built on small, explainable models (TF-IDF / BM25 / LSA search, Naive Bayes / Logistic Regression topic classifier, a mastery model) that run on free hosting. Around the core tutor it has everything a real course needs: exams, a Study Studio, the student's own files, a chat assistant (Rafiq), chat, notifications, badges, calendar, reports, a data vault, a danger zone and a visitors page.

**Key decisions**
| Decision | Why |
|---|---|
| Small classical models instead of a large language model | must run on PythonAnywhere free plan, explainable, never invents (answers are extracted from slides) |
| "Not found" gate = similarity θ **and** word coverage c, tuned on training data only | refuses off-topic questions without leaking test data into the threshold |
| Flask + Jinja + one CSS design kit, no front-end framework | simple to host and to explain in the defense |
| SQLite for the activity log (was Excel) | Excel rewrite on every visit made pages slow and blocked `git pull` |
| Accounts with university code; doctors approved by hand; no guest | real users only |
| Repository private; accounts/logs/uploads git-ignored | privacy of students' data |
| Seven Mechatronics courses replace the AI + MAM336 data (15 Nov), then twenty (16 Nov, material v7) | the lecturer's real program material; AI course kept hidden for tests |
| Model chosen by 5-fold CV on training questions, never on the test set (16 Nov) | honest numbers |
| New name **Masar · مسار**, palette *Indigo Route* (#3B4BC8 / #26318F / #FF7A59), path-to-flag logo (16 Nov) | the owner chose it from five proposals; see docs/BRAND.md |
| Licence-key gate (16 Nov) | the site starts only with the owner's key (env `MASAR_LICENSE_KEY` or `secrets/licence.key`); only a hash is in the code |
| Image model = CNN + OCR fusion (16 Nov) | slides share one template: pixels alone cannot separate 140 lectures |

**Numbers today:** 20 visible courses · 140 lectures · 2,100 slides · 8,400 bank questions · topic model 87.7 % · search Top-3 90.1 % · image model 90.0 % (140 lectures) · 112 automatic tests · 110+ commits · 4 Colab notebooks.

---

## 2. Chats index

| Chat File | Title | Created | Last Updated | Status | One-line Summary |
|---|---|---|---|---|---|
| `chats/2026-11-09_studymate-build.md` | StudyMate — build, deploy, defense (volumes 1–2) | 2026-11-09 | 2026-11-20 18:19 | In Progress | the whole project, from the first Flask page to the Mechatronics courses, Rafiq, My files and this MAIN file |

(Earlier work on the same project before 9 Nov — prototypes, design study, dataset preparation — is summarised in §12.)

---

## 3. The data

### 3.1 Twenty Mechatronics courses (7 since 15 Nov, 20 since 16 Nov — material v7)
Built from the lecturer's folder `1E Course Study Assistant\Course Material` (`Mechatronics_Lectures_v7`, `Mechatronics_Question_Banks_v7`) by `scripts/build_mechatronics.py`. Each course: 7 lectures × 15 slides (PDF + structured JSON), and a question bank of **420 questions** (37 MCQ + 23 T/F per lecture) with answers and explanations. The official course-code Excel in that folder was rewritten with the 20 codes, names and results (copy in `docs/course_codes.xlsx`).

| Code | Course | العربية | Lectures | Slides | Bank questions |
|---|---|---|---|---|---|
| AUTO | Automotive Engineering | هندسة السيارات | 7 | 105 | 420 |
| AUTN | Autonomous Systems Engineering | هندسة الأنظمة الذاتية | 7 | 105 | 420 |
| BIOM | Biomechatronics | الميكاترونكس الحيوية | 7 | 105 | 420 |
| CTRL | Control Systems Engineering | هندسة نظم التحكم | 7 | 105 | 420 |
| ROBO | Robotics Engineering | هندسة الروبوتات | 7 | 105 | 420 |
| SENA | Sensors and Actuators | الحساسات والمشغلات | 7 | 105 | 420 |
| EPLC | Embedded Systems and PLC Automation | النظم المدمجة وأتمتة المتحكمات المنطقية المبرمجة | 7 | 105 | 420 |
| FLUD | Fluid Mechanics | ميكانيكا الموائع | 7 | 105 | 420 |
| PELC | Power Electronics | إلكترونيات القدرة | 7 | 105 | 420 |
| STAT | Statics | الاستاتيكا | 7 | 105 | 420 |
| DYNA | Engineering Dynamics | الديناميكا الهندسية | 7 | 105 | 420 |
| STRM | Strength of Materials | مقاومة المواد | 7 | 105 | 420 |
| THRM | Engineering Thermodynamics | الديناميكا الحرارية | 7 | 105 | 420 |
| HEAT | Heat Transfer | انتقال الحرارة | 7 | 105 | 420 |
| MDSN | Machine Design | تصميم الآلات | 7 | 105 | 420 |
| CIRC | Electric Circuits | الدوائر الكهربية | 7 | 105 | 420 |
| EMCH | Electrical Machines | الآلات الكهربية | 7 | 105 | 420 |
| DLOG | Digital Logic Design | التصميم المنطقي الرقمي | 7 | 105 | 420 |
| SIGS | Signals and Systems | الإشارات والنظم | 7 | 105 | 420 |
| MCNC | Manufacturing Processes and CNC | عمليات التصنيع والتحكم الرقمي CNC | 7 | 105 | 420 |
| | **Total** | | **140** | **2,100** | **8,400** |

Files per course (all in the repository):
| File | Content |
|---|---|
| `data/<CODE>/course.json` | code, names EN/AR, doctor, `hidden` flag |
| `data/<CODE>/lectures/*.pdf` | the lecture slides |
| `data/<CODE>/lecture_json/*.json` | the slides as structured text (extra training text) |
| `data/<CODE>/question_variants.csv` | training questions attached to their best slide (index expansion) |
| `data/<CODE>/question_bank_source/*.pdf` | original banks (questions only, and with answers) |
| `data/<CODE>/passages.csv` | one row per slide — the text search answers from |
| `data/<CODE>/topics.csv`, `topic_map.csv` | one topic per lecture (EN/AR names, prerequisites) |
| `data/<CODE>/questions_labeled.csv` | the 420 questions labelled with their lecture, each **train** or **test** |
| `data/<CODE>/question_bank.csv` | practice questions with two hints each |
| `data/<CODE>/exams/bank.json` | exam bank (420 questions with answers) |
| `data/<CODE>/offtopic_test.csv` | 40 off-course questions (EN + AR) that must be refused |
| `models/<CODE>/` | `topic_classifier.joblib`, `search_index.joblib`, `search_threshold.joblib` |
| `static/reports/<CODE>/` | `training_metrics.json`, `confusion_matrix_logreg.png`, `confusion_matrix_nb.png`, `per_class_f1.png`, `auto_metrics.json` |

### 3.2 The original course (hidden)
*Artificial Intelligence* — 7 lectures, 200 slide passages, 12 topics, 466 hand-written labelled questions. Kept in `data/AI` with `hidden: true` for the automatic tests and the November report (`STUDYMATE_SHOW_HIDDEN=1` shows it). The Automotive MAM 336 course (scanned PDFs, OCR) was removed on 15 Nov.

---

## 4. AI models and results

| Component | Method | File |
|---|---|---|
| Slide search | TF-IDF + cosine (default), BM25, LSA (TruncatedSVD), Hybrid TF-IDF+LSA, optional neural embeddings (fastembed); best method auto-picked per course | `core/search.py`, `core/neural.py` |
| "Not found" gate | best similarity ≥ θ **and** ≥ c of question words exist in the course (typos tolerated with difflib); θ, c grid-searched on training questions + half the off-topic set, reported on the rest | `core/search.py` |
| Topic classifier | TF-IDF word 1–2-grams + char 3–5-grams → Multinomial NB / Logistic Regression; slide texts added to training; 5-fold CV; best kept | `core/classifier.py` |
| Topic re-ranking | slide score × (1 + w·P(topic)) | `core/search.py` |
| Mastery | m ← m + 0.35 (outcome − m); outcome 1 / 0.7 / 0.4 / 0 (no hint / 1 / 2 hints / wrong); red < 0.40 ≤ amber < 0.70 ≤ green | `core/mastery.py` |
| Study next + spaced review | weakest topic whose prerequisites are green; reviews after 1, 3, 7 days | `core/topics.py`, `app.py` |
| Arabic questions | course-term glossary → English slide terms | `core/search.py` |
| Images | OCR (Tesseract EN+AR) for picture-only slides and photo questions; MobileNetV2 CNN on Colab for lecture pictures | `core/photoq.py`, `notebooks/` |
| Exam grading | answer key (MCQ / true-false); essays by similarity + keywords (full / half / zero) | `core/exams.py` |
| Study Studio | extractive summary, key terms, definitions, flash cards, cloze quiz, mind map, infographic, read-aloud — only from slides | `core/studio.py` |
| Rafiq | intent router (EN / AR / Franco), permission filter, fallback to slide search | `core/assistant.py` |
| My files | per-student index over own notes + topic tagging with the course classifier | `core/myfiles.py` |
| Password generator | trigram language model + `secrets` | `core/passgen.py` |

### 4.1 Results — Mechatronics (84 held-out questions per course, 80/20 stratified split, random_state 42)
16 Nov round: slide JSON text added to training, NB + LR soft-vote ensemble, model chosen by 5-fold CV on training questions only, search index expanded with training questions (2-fold cross-fitted threshold). Before: 7 courses, mean NB 84.0 % / LR 83.2 %.

| Course | NB | LR | Ensemble | Kept (train-CV choice) | Search Top-1 / Top-3 | Off-topic refused |
|---|---|---|---|---|---|---|
| AUTO | 85.7% | 83.3% | 85.7% | 85.7% (Ens) | 73.8% / 81.0% | 19/20 |
| AUTN | 88.1% | 88.1% | 89.3% | 88.1% (NB) | 78.6% / 90.5% | 20/20 |
| BIOM | 91.7% | 89.3% | 91.7% | 91.7% (Ens) | 81.0% / 90.5% | 19/20 |
| CTRL | 88.1% | 86.9% | 86.9% | 86.9% (Ens) | 77.4% / 88.1% | 16/20 |
| ROBO | 77.4% | 78.6% | 77.4% | 78.6% (LR) | 71.4% / 85.7% | 20/20 |
| SENA | 94.0% | 89.3% | 92.9% | 89.3% (LR) | 86.9% / 94.0% | 19/20 |
| EPLC | 89.3% | 83.3% | 89.3% | 83.3% (LR) | 77.4% / 86.9% | 18/20 |
| FLUD | 89.3% | 84.5% | 86.9% | 86.9% (Ens) | 82.1% / 92.9% | 19/20 |
| PELC | 78.6% | 79.8% | 79.8% | 78.6% (NB) | 75.0% / 91.7% | 20/20 |
| STAT | 84.5% | 86.9% | 86.9% | 86.9% (Ens) | 79.8% / 90.5% | 20/20 |
| DYNA | 83.3% | 77.4% | 82.1% | 82.1% (Ens) | 84.5% / 92.9% | 20/20 |
| STRM | 94.0% | 94.0% | 94.0% | 94.0% (LR) | 82.1% / 90.5% | 20/20 |
| THRM | 81.0% | 78.6% | 81.0% | 81.0% (Ens) | 71.4% / 84.5% | 19/20 |
| HEAT | 89.3% | 85.7% | 90.5% | 89.3% (NB) | 75.0% / 86.9% | 19/20 |
| MDSN | 89.3% | 90.5% | 89.3% | 89.3% (Ens) | 88.1% / 94.0% | 20/20 |
| CIRC | 96.4% | 92.9% | 96.4% | 96.4% (Ens) | 83.3% / 91.7% | 20/20 |
| EMCH | 91.7% | 86.9% | 90.5% | 91.7% (NB) | 82.1% / 97.6% | 19/20 |
| DLOG | 96.4% | 92.9% | 92.9% | 92.9% (Ens) | 79.8% / 92.9% | 19/20 |
| SIGS | 88.1% | 84.5% | 85.7% | 88.1% (NB) | 78.6% / 89.3% | 20/20 |
| MCNC | 91.7% | 88.1% | 92.9% | 92.9% (Ens) | 89.3% / 89.3% | 20/20 |
| **Mean** | 88.4 % | 86.1 % | 88.1 % | **87.7 %** | 79.9 % / 90.1 % | 386/400 |

### 4.1b Image model (16 Nov)
2100 slides as images; 1478 train / 202 validation / **420 test phone-like photos**.
| Model | Course (20) | Lecture (140) |
|---|---|---|
| November: CNN only, AI course (7 lectures, 250 pictures) | — | 26% |
| CNN only (MobileNetV2 transfer learning) | 19.8% | 4.5% |
| OCR + text model | 93.8% | 89.8% |
| CNN + OCR combined (w = 0.1) | 93.6% | 90.0% |

CNN = MobileNetV2 ImageNet transfer learning + softmax head (weights fetched from GitHub releases); OCR = Tesseract → TF-IDF → P(course)·P(lecture|course); fusion weight 0.1 chosen on validation. The site uses the text half after "Ask with a photo" (`core/photorouter.py`) to say which course/lecture a picture is from. Figures: `static/reports/image_model/`; script `scripts/train_image_model.py`; Colab `notebooks/StudyMate_Image_Model_v2.ipynb`.

### 4.2 Results — original AI course (November report)
Logistic Regression **91.5 %** (macro-F1 0.913), NB 84.0 %, 5-fold CV 91.2 % · Search TF-IDF Top-1 **80.9 %**, BM25 Top-3 **90.4 %** · improvement round Top-1 75.5 → 80.9 % · off-topic 10/10 required + 22/25 unseen refused · typos 89.4 % · Arabic 10/10 · image CNN 26 % (chance 14 %, too few pictures; replaced on 16 Nov by the CNN + OCR model above) · ask with a photo 6/6.

### 4.3 Colab notebooks
`notebooks/StudyMate_Search_Models.ipynb` (search + classifier, upload your PDFs) · `StudyMate_Image_Recognition.ipynb` (pictures → CNN → image search) · `StudyMate_Colab_Test.ipynb` (end-to-end). Results zip can be uploaded straight to the AI-models page (`/api/colab-upload` with the site token).

---

## 5. Features — student

| Feature | Route | What it does |
|---|---|---|
| Sign-in / register | `/start`, `/register/student` | username + password, university code required, remember me, 5 tries then 15-min lock with support pop-up, forgot password e-mails a strong password, eye button, strong-password generator |
| Choose courses | `/my-courses` | the student picks his courses (20 cards, search box, Add / Added control, count); each doctor sees only his own students |
| Home | `/home` | greeting, weekly activity chart, profile ring, week calendar, study plan, weak topics, continue where you stopped, recent questions/exams, course chips |
| **Ask** | `/ask` | question in English, Arabic or Franco → detected topic + confidence, quick answer built only from retrieved slides, 3 best slides (lecture · slide) with slide image, best sentence + "show more", "was this helpful?", save the question |
| Ask with a photo | `/ask/photo` | OCR (EN+AR) turns a picture into text; the image model says which course / lecture it is from and offers to switch |
| Not found | `/ask` | off-topic questions refused with a clear message |
| **Practice** | `/practice` | questions per topic, two hints, every answer updates the topic level; **mistakes review mode** (`?mode=mistakes`) goes through questions whose last answer was wrong |
| **Progress** | `/progress` | every topic red / amber / green; "study next" with reason; spaced reviews |
| Study plan | `/plan` | day-by-day plan from the weak topics; with an exam date every topic below 80 % is spread over the days left and the day before the exam is a full review |
| **Exam countdown** | home card, `/plan`, `POST /exam-date` | the student sets his own exam date per course (`data/exam_dates.json`, `core/examdate.py`) → days left; falls back to the exam the doctor scheduled |
| Saved questions | `/saved` | starred questions and answers |
| **Study Studio** | `/studio` | per lecture or all: quick quiz (topped up to 10 from the course question bank when the slides give fewer — `bank_quiz()` in `app.py`), mind map (export as image), videos (files + YouTube); shelf to Exams, Progress, Materials, My files; ask with a photo |
| **My files** | `/my-files` | after choosing files they are listed with **Read** and **Remove** buttons; upload own notes/summaries/slides (PDF, Word, PowerPoint, text, photos; 15 files/course, 15 MB/file, 80 MB/student, OCR up to 10 pages) → summary report (pages, terms, review time, definitions), flash cards, quiz, mind map linking files to course lectures, search inside them, notes: topics not covered, weak topics present with pages to read |
| **Exams** | `/exams` | choose number of questions → random questions, timer = sum of their minutes, autosave + resume, automatic grading, result with mistakes, history; **closes by itself when time is over**: page locks, saves and hands in (clock counts to a fixed moment); a bar on every other page shows the time left and hands in at zero; reopening an expired exam grades the saved answers |
| **Backups** | archive icon → `/backup` | his own data copied every day he visits (last 7 kept), copy now, download, full copy with his My-files uploads |
| Materials | `/materials` | lecture PDFs, download all as zip |
| Rafiq | round button on every page | see §8 |
| Badges | `/badges` | 25 automatic badges (days, streak, questions, practice, topics, exams, habits) + doctor's custom badges |
| Calendar | `/calendar` | exams and events scheduled by doctors |
| Notifications | bell, `/notifications` | badges, exams, announcements, chat, reminders |
| Chat | `/chat` | direct messages after the other side accepts, files, read ticks, block, close |
| Help + support | `/help`, support button | editable FAQ; message to the admin |
| Profile | `/profile` | photo, name, password change, delete my account (with password) |
| Interface | everywhere | Arabic / English, light / dark, phone / tablet / laptop layouts, quick search in the top bar, live Cairo clock |

## 6. Features — doctor

| Feature | Route | What it does |
|---|---|---|
| Account request | `/register/doctor` | name, username, password, department → approved by the main admin; sees **only his courses** |
| Doctor home | `/overview` | his courses, students, exams, questions, calendar, recent students |
| Content | `/admin` | tabs Lectures / Courses / Maintenance: upload several lecture PDFs (progress bar) → passages, topics, index, automatic evaluation rebuilt; delete one, several or all lectures; videos + YouTube links |
| Exams | `/exams/manage` | tabs Questions / Settings / Results: upload bank (PDF / Word / Excel / CSV, Arabic and English paired by number, answer-key-only file accepted), true/false detection, question-type counts, minutes per type, ready exam option, delete bank; read and export attempts |
| Data dashboard | `/dashboard` | most asked topics, lowest practice scores, students per colour, visits, **students at risk** with remind button, questions follow-up (unanswered questions) |
| Weekly report | `/report`, `/report/<code>` | per course: totals, questions the slides could not answer |
| Announcements, calendar, chat, custom badges, students list, log as Excel (his courses only) | | |

## 7. Features — main administrator and sub-administrators

| Feature | Route | What it does |
|---|---|---|
| Admin home | `/overview` | doctors, students (per course), traffic, courses, calendar, admins card |
| Accounts | `/doctors`, `/admins`, `/students` | approve doctor requests, random doctor passwords, sub-admins with 9 permission ticks (select all), delete students (one / many, with all their data), exports |
| Course codes | `/all-courses`, Content | official course-code list from an Excel upload; delete any course |
| **AI models page** | `/evaluation` (second password) | how the models work; training results of the course (NB/LR/ensemble, CV, 3 confusion matrices, F1/lecture, search); image model results + confusion matrices; automatic evaluation of every course: Top-1 / Top-3 / MRR of 4 search methods, off-topic test, confusion matrix, history after each upload, improvement advice, Colab notebooks + results upload, editable threshold |
| **Site visitors** | `/visitors` | device, system, browser, IP, country and provider (offline GeoIP2Fast), busiest hours, latest visits with search — **10 per page, numbered pages**, page 1 refreshes itself every 20 s |
| **Rafiq conversations** | `/rafiq-log` | every message to Rafiq + its answer kept permanently in `data/assistant_archive/` (user's "new chat" only clears his window): people, conversations, most asked requests, not-understood messages, Excel |
| Activity log | `/audit` | every admin action, readable |
| Support inbox | `/support-inbox` | messages, password reset shown once (unlocks the account) |
| Announcements, badges admin | `/announcements`, `/badges-admin` | site-wide notices; badge creator |
| **Data vault** | `/vault` (own password, from the profile only) | every person: account, activity, chats, uploaded files, photo questions; Excel per person and for all; 20-minute timeout; every view logged |
| **Danger zone** | `/vault/danger` | scheduled deletion of chosen data or the whole site: typed sentence → choice → 10-second warning → security code → 3 h / 24 h waiting period that can be cancelled → closed page |
| Log export | `/dashboard/logs.xlsx` | SQLite log exported to Excel |
| **Site backups** | `/backup` (main admin) | `core/backup.py`: daily automatic site copy on the first request of the day (background thread) + hand-made copies; everything not in git (logs.db via SQLite backup API, data/*.json, attempts, avatars, chats, My files, Rafiq …; course slides excluded); last 7 daily + 5 manual kept in `backups/` (git-ignored); download, delete, put back (admin password, safety copy first, audit-logged) |
| Optional | | private Google-Sheet sync of doctors (`SHEET_SYNC=1`), e-mail via Brevo / Resend / SMTP |

## 8. Rafiq (رفيق), the chat assistant
- Round button on every signed-in page; panel with chips; answers in the user's language; conversation **saved** (last 80 messages, `data/assistant/<user>.json`), clear button.
- **Layer 1 (built, free):** normalise Arabic (hamza, ة, "ال"), bag-of-words scoring with typo tolerance, Franco words; ~30 intents — students: ask, practice, exams, progress, plan, badges, saved, calendar, materials, my files, studio, chat, notifications, profile, my courses; staff: dashboard, report, content, exams manage, students, doctors, admins, announcements, badges admin, support inbox, visitors, audit, vault; both: support, help, dark mode, small talk ("who are you" → «أنا رفيق»).
- **Permission gate:** a page the user cannot open is never offered.
- **Fallback:** anything that is not a page request goes to the slide search and returns the best slide.
- Every message logged in the `Assistant` table of `logs.db`, and the full exchange (question + answer + request + page) archived per person for the main admin (`/rafiq-log`); a note in the panel says conversations are kept.
- **Layer 2 (not built):** free LLM (Groq / Gemini) answering only from retrieved slides with sources, at `core/assistant.py: fallback()`.

## 9. Design system and interface
- One CSS design kit (`static/css/kit.css`) for the three sides: slate-blue palette, Inter / Arabic type, line SVG icons (`core/icons.py`) that follow the theme, one search field (icon + clear), one drop-down style, chips/tabs with sliding background, cards with lift, button ripple, one empty-state block, quiz answers with letters and right/wrong animation.
- Header: one row, centred menu with labelled pills, notifications bell, language menu, dark mode, exit button with the user's name; menus open above page bars (z-index 70).
- RTL Arabic everywhere; translations in `core/i18n.py` (`T[key] = (en, ar)`).
- Responsive: phone (390 px), tablet, laptop; CSS/JS cached a week with a version stamp.

## 10. Architecture, storage and technology
```
Browser (Jinja2 pages, kit.css, small JS)  ──►  Flask app.py (routes, roles, permissions, i18n)
    core/search · classifier · mastery · topics · studio · exams · assistant · myfiles · logger · visitors · vault · wipe · chat · notify · badges …
    data/<CODE>/ (slides, banks, topics) · models/<CODE>/ (joblib) · logs.db (SQLite, WAL) · data/*.json (accounts, chat, notifications …)
```
| Layer | Tools |
|---|---|
| Web | Python 3, Flask, Jinja2, HTML, CSS, JavaScript |
| ML | scikit-learn, rank_bm25, joblib, fastembed (optional) |
| Documents / images | pdftotext / pypdf, Pillow, Tesseract OCR, python-docx, python-pptx, openpyxl, pandas |
| Deep learning | TensorFlow / Keras, MobileNetV2 (Colab) |
| Storage | SQLite `logs.db` (tables per old sheet + `Assistant`; one-time import of `logs.xlsx`; `log_to_excel` name kept), JSON files, joblib models |
| Monitoring | GeoIP2Fast (offline) |
| Quality | pytest (112 tests, isolated temp logs), Playwright screenshots |
| Hosting | GitHub (private) → PythonAnywhere free plan |

## 11. Security and privacy
- Passwords stored only as salted one-way hashes (Werkzeug); 5 wrong tries → 15-minute lock.
- Role + permission checks on every route; a doctor sees only his courses and students; Rafiq never offers a forbidden page.
- Doctors approved by hand; university code required; no guest access.
- Data vault with its own password, timeout and audit of every view; danger zone with several confirmations and a cancellable delay.
- Student files private to their owner; files served only from known folders.
- Accounts, logs, chat, uploads, assistant history and secrets git-ignored; repository private; read-only fine-grained token on the server.
- Daily backups (site + per person, 7 days) since 16 Nov; off-site copy is by hand (weekly download → Google Drive).
- **Not done yet:** CSRF tokens on forms, new `SECRET_KEY` + admin password rotation.

## 12. How the project evolved

| Stage | Date (2026) | What changed |
|---|---|---|
| **V0 — prototypes** | early Nov | demo content with TF-IDF / BM25 + classifier; experiments with local RAG models; then the real AI-course PDFs, 12 topics, first measured results |
| Design study | 9 Nov | e-learning dashboard designs compared; the "Edu" dashboard look chosen |
| **V1 — plain Flask** | 9 Nov 16:10 | first commit: Ask, Practice, Progress, Evaluation, Dashboard; Excel log; sign-in with a student code; default Bootstrap-like look |
| **V2** | 9 Nov | Arabic interface (RTL), dark mode, several courses (Automotive MAM 336 from scanned PDFs with OCR), guest mode, lecturer + admin merged, doctor accounts with private codes, course search drop-down, Google-Sheet mirror |
| Hosting | 9–11 Nov | Hugging Face Spaces (Docker became paid) → Render (needed a card) → **PythonAnywhere**; repo moved to `pikachu8240/StudyMate` |
| **V3** | 11 Nov | username + password accounts, register, forgot password; **exams** (bilingual banks, random timed exams, essay grading); translation; materials; students choose courses; student home dashboard; calendar; notifications; profile; LSA + Hybrid search; 5-try lock + support inbox; password generator; badges; mistakes review; chat |
| **V4 — Edu design** | 11–12 Nov | light dashboard UI, capsule icon nav, two-panel sign-in, **Study Studio**, help/FAQ, hidden AI-models page, slate-blue palette, auto-evaluation, videos, Colab notebooks, neural search option, doctor insights, OCR of slide pictures, quick search, Calm-Academic top bar, admins with permissions |
| **V5** | 12–14 Nov | saved questions, study plan, announcements, weekly report, activity log; two-step registration (university code / doctor request), chat requests + block, guest removed; delete students; model improvement round (bigger tests, query variants, leak-free threshold); final report; **ask with a photo**; **data vault** |
| **V6 — one design kit** | 14 Nov | line icons instead of emoji, one search field, one drop-down, chips/tabs, empty states, micro-interactions, layout fixes |
| **V7** | 14 Nov | **danger zone**, **site visitors** page |
| **V8** | 14–15 Nov | log moved from Excel to **SQLite**; **Rafiq** (layer 1) with saved conversations; header menus fixed; **My files**; defense reports AR/EN + presentation; repo private |
| **Mechatronics** | 15 Nov | seven courses from the lecturer's material: 49 lectures, 2,940 questions, models trained and evaluated per course, confusion matrices, training data in the repo; README rewritten with dated change log |
| **MAIN** | 16 Nov | this master file + the Arabic illustrated PDF |
| **V9** | 16 Nov | exam countdown + plan spread to the exam, exams close by themselves at time-up (+ running-exam bar), studio quiz topped up from the bank, daily backups for the site and every person (archive icon, backup page per role, restore for the main admin) |
| **V10** | 16 Nov | 20 courses (material v7), stronger models (87.7 % / Top-3 90.1 %), image model CNN + OCR (26 % → 90.0 %), Rafiq conversations page, visitors paging, new course cards, upload Read/Remove buttons, dark-mode and header-link fixes, LICENSE / AUTHORS / CITATION, commits under the owner's account |
| **V11 — Masar** | 16 Nov | renamed to **Masar · مسار**: logo in the header, sign-in page and browser tab, Indigo Route palette (light + dark), e-mails and texts renamed; licence-key gate with an “Unlicensed copy” page |

## 13. Problems met and how they were solved
| Problem | Solution |
|---|---|
| Pages slow: every visit rewrote the Excel file | async writer + cached reads, then SQLite |
| Paraphrased questions missed their slide | index expansion with bank questions and student phrasings (+5.4 pts Top-1); LSA / neural options |
| Threshold looked better than it was (tuned on its own test) | tune on training + half the off-topic set, report on the rest |
| Default threshold refused valid Mechatronics questions | per-course leak-free grid search in the build script |
| Picture-only slides not found | OCR of slide pictures (cached); ask with a photo |
| Free hosting cannot run heavy models | Colab as the lab; results uploaded to the site; graceful fallbacks |
| Hosting failures (HF Docker paid, Render needs a card) | PythonAnywhere free plan, updates by `git pull` |
| `git pull` blocked by `logs.xlsx` | log untracked, then SQLite; one-line fix documented |
| `git pull` asked for a password after the repo became private | fine-grained read-only token + `credential.helper store` |
| GitHub API refused making the repo private through the proxy | done by hand in GitHub settings |
| Guest access and fake doctor accounts | university code, doctor requests approved by hand |
| Crowded menus, different icons per page | Study Studio, one design kit, Rafiq |
| One button could delete everything | danger zone (sentence, code, countdown, cancellable delay) |
| Notifications menu slid under the course bar | header z-index above every page bar |
| `ValueError: NaN` when regenerating a course whose bank has no slide numbers | index ignores bank rows without numeric lecture/slide |
| Tests wrote into the real log and assistant history | autouse temp fixture; patched paths |

## 14. Run, test, deploy and update
```bash
git clone https://github.com/pikachu8240/StudyMate.git && cd StudyMate
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python app.py                       # http://127.0.0.1:5000
python -m pytest -q                 # 112 tests
python scripts/build_mechatronics.py "<Course Material>"   # rebuild + retrain
python scripts/write_training_report.py                    # docs/TRAINING_RESULTS.md
```
Environment: `LECTURER_PASSWORD`, `SECRET_KEY`, `STUDYMATE_MODELS_PASSWORD`, `STUDYMATE_TZ` (Africa/Cairo), `BREVO_API_KEY` / `RESEND_API_KEY` / `SMTP_*` + `MAIL_FROM`, `SHEET_SYNC`, `STUDYMATE_SHOW_HIDDEN`.

**Update the live site:** `cd ~/StudyMate && git pull` → Web tab → **Reload** → Ctrl+Shift+R. If refused because of `logs.xlsx`:
`cd ~/StudyMate && cp logs.xlsx ~/logs_backup.xlsx && git checkout -- logs.xlsx && git pull && cp ~/logs_backup.xlsx logs.xlsx`.

**Working rules for every change:** push to GitHub; add new features to the right README section; `python scripts/update_changelog.py "<message>"` adds the dated entry (Cairo time) to README §14; send the README after each change; update this MAIN file.

## 15. Project layout
```
app.py, config.py           Flask routes; paths, courses, settings
core/                       search, classifier, mastery, topics, studio, exams, assistant, myfiles, logger (SQLite),
                            visitors, vault, wipe, i18n, icons, chat, notify, badges, photoq, passgen, mailer …
templates/, static/         pages, kit.css, JavaScript (assistant.js, studio.js, ui.js …)
data/<CODE>/                lectures, bank sources, passages, topics, labelled questions, exam bank, tests
models/<CODE>/              classifier, search index, threshold
static/reports/<CODE>/      metrics, confusion matrices, charts
scripts/                    build_mechatronics.py, write_training_report.py, update_changelog.py, train.py, evaluate.py
notebooks/                  Colab notebooks
tests/test_studymate.py     112 tests
docs/                       MAIN AR PDF, TRAINING_RESULTS.md, defense/, DEPLOY.md, HANDOVER.md, USER_TEST.md, screenshots/
```

## 16. Documents delivered
| Document | |
|---|---|
| `docs/1E_Course_Study_Assistant_Volume_1_and_2.md` | the full story, volume 1 and volume 2 |
| `LICENSE`, `AUTHORS.md`, `CITATION.cff` | ownership: view and grading only without written permission |
| `MAIN.md` (this file) + `docs/StudyMate_MAIN_AR.pdf` | master overview; Arabic illustrated version |
| `README.md` | the repository's front page with the dated change log |
| `docs/TRAINING_RESULTS.md` | data, training, results, every confusion matrix |
| `docs/defense/StudyMate_Report_AR.pdf`, `_EN.pdf` | defense reports (15 Nov) |
| `docs/defense/Masar_Presentation.pptx` / `.pdf` | **Masar** presentation: 36 slides with speaker notes — StudyMate → Masar, version history, the three workflows, every model and algorithm, results (20 Nov) |
| `docs/Masar_Report_AR.pdf` | full Arabic report for the teaching assistant (67 pages, 117 figures): old vs new name, the three workflows, every algorithm (replaces Masar_MAIN_AR.pdf) |
| `docs/video/Masar_Demo.mp4` | demo video, 7 min 53 s, 1280×720: animated intro and story, student (Ahmed Hallawa), doctor and admin workflows with captions and animated algorithm cards |
| `docs/defense/StudyMate_Presentation.pptx` / `.pdf` | first presentation (StudyMate, 15 Nov) |
| `docs/StudyMate_Final_Report.pdf` | academic report (AI course) |
| `docs/DEPLOY.md`, `HANDOVER.md`, `USER_TEST.md` | hosting, hand-over, real-user test protocol |

## 17. Open items and ideas (not done yet)
**Pending**
- PythonAnywhere: put the licence key in `~/StudyMate/secrets/licence.key` before reloading, or the site shows “Unlicensed copy”.
- PythonAnywhere: `pip install --user geoip2fast` (visitors show "Unknown" country without it).
- PythonAnywhere: move aside old courses with the same codes (e.g. AUTO, BIOM) before the first pull of the new courses; install `python-pptx` for PowerPoint uploads; Tesseract for OCR.
- Security: CSRF tokens, rotate `SECRET_KEY` and admin password.
- Rafiq layer 2 (free LLM grounded in slides).
- Real 5-student user test (`docs/USER_TEST.md`).
- Project 2 (Counselling Unit assistant) is a separate project.

**Ideas proposed on 16 Nov** (chosen and built: exam countdown, daily backups, studio quiz fix, plus exam auto-close) — still open: mistakes notebook with the reason of each mistake; shared course notebook (approved by the doctor); question of the day; challenge between two friends; "ask the doctor" queue; lecture heat-map for the doctor; scheduled weekly mini-exams; exam-cheating signals; anonymous course feedback; control-office export format; site health page; retraining from "was this helpful?"; course comparison board; PWA phone app; score prediction; question generation from slides with doctor approval; Moodle LTI + university sign-in; PostgreSQL and own domain.
**Already present (not to be re-proposed):** mistakes review mode in Practice, weekly report for the doctor, study plan + spaced review, read-aloud, revision slides.

---

## 18. Global change log (every commit, newest first, Cairo time)

115 changes in total.

### Friday 20 November 2026

| Time | Change |
|---|---|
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
