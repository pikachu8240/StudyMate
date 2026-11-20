# 1E Course Study Assistant project (Masar, formerly StudyMate) — Volume 1 and Volume 2

**StudyMate · AI Lab Project 1E · Benha University, Faculty of Engineering, Mechatronics**
**Owner:** Ahmed Esam Yahia (Ahmed Hallawa) · GitHub `pikachu8240` · © 2026, all rights reserved (see `LICENSE`)
**Last updated:** 2026-11-20 18:19 (Africa/Cairo)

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
### Volume 1 — 14 changes

| Date | Time | Change |
|---|---|---|
| 2026-11-09 | 16:10 | StudyMate: course study assistant (Flask) + Render deploy config |
| 2026-11-09 | 16:42 | Arabic/English interface, dark mode, multi-course support |
| 2026-11-09 | 16:42 | Reset logs.xlsx (empty, with the course column) |
| 2026-11-09 | 17:06 | Add Automotive Engineering course, guest mode, lecturer-only evaluation, admin help |
| 2026-11-09 | 17:32 | Admin: delete lecture / delete course; search-method hint on the Ask page |
| 2026-11-09 | 18:57 | Admin: upload several lecture PDFs at once |
| 2026-11-09 | 19:07 | Merge Lecturer and Admin into one Admin area; hide student pages while in Admin |
| 2026-11-09 | 19:19 | Remove course name next to the site name in the header |
| 2026-11-09 | 19:25 | Doctor accounts with private codes, per-doctor courses and data, course search drop-down |
| 2026-11-09 | 19:30 | Start page: course picker is a searchable drop-down |
| 2026-11-09 | 19:37 | Start page: type directly in the course field to search |
| 2026-11-09 | 19:41 | README and presentation outline: final version |
| 2026-11-09 | 19:45 | Data card: glossary count |
| 2026-11-10 | 00:50 | Doctors: random password, own password change, private Google Sheet sync (admin only) |

### Volume 2 — 101 changes

| Date | Time | Change |
|---|---|---|
| 2026-11-11 | 15:58 | Admin: hide Google Sheet connection card until key file or SHEET_SYNC=1 |
| 2026-11-11 | 16:13 | Accounts (username/password, register, forgot, remember me), exams, Arabic translation, materials, admin exports |
| 2026-11-11 | 16:28 | Exams: ignore PDF headers/footers, accept an answer-key-only file |
| 2026-11-11 | 16:28 | Fix the new exam parser test |
| 2026-11-11 | 16:42 | Student home dashboard, UI polish, exams: live language, essay similarity grading, results history |
| 2026-11-11 | 16:52 | Students choose their courses; each doctor sees only his own students; site-wide UI polish |
| 2026-11-11 | 17:02 | Edu theme: light dashboard UI, capsule icon nav, new student home (activity chart, profile ring, week calendar, study plan) |
| 2026-11-11 | 17:08 | Doctors sheet section: English only (table headers, title, notes) |
| 2026-11-11 | 17:11 | Admin/doctor: delete several lectures (or all) of a course in one step |
| 2026-11-11 | 17:24 | Admin/doctor home page: doctors, students, traffic, courses (doctor: courses, students, exams, questions); students card shows per-course breakdown |
| 2026-11-11 | 17:39 | Remove page lag: async visit logging, cached Excel reads, faster fade-in, no hover-expanding nav, no web-font import |
| 2026-11-11 | 18:01 | Add calendar with exam scheduling, notifications bell, profile page with photo, doctors and courses pages; reorder admin cards |
| 2026-11-11 | 18:12 | Remove the course drop-down from the top bar; students switch course with chips on their home page |
| 2026-11-11 | 20:54 | Semantic search (LSA) and hybrid TF-IDF+LSA, selectable on Ask page and compared in Evaluation |
| 2026-11-11 | 21:07 | Login: 5 tries per account with support pop-up (EN/AR); support icon + message form; admin support inbox |
| 2026-11-11 | 21:14 | Strong password generator (trigram language model + secrets) on register and profile pages |
| 2026-11-11 | 21:24 | Forgot password: strong random password e-mailed with the login-details template (Brevo/Resend/SMTP), saved only after sending |
| 2026-11-11 | 21:28 | Nav icons: click shows an animated tooltip (name + what it does), AR/EN |
| 2026-11-11 | 21:34 | Admin password reset from the support inbox (shown once, works at once, unlocks); icon tooltips on hover |
| 2026-11-11 | 21:37 | Eye button on every password field; generated password fills the fields (shown) instead of a separate line |
| 2026-11-11 | 21:43 | Remove the footer line everywhere and the main-admin password note from the profile page |
| 2026-11-11 | 22:05 | Badges (25, days/streak/questions/practice/topics/exams/habits) with page, nav icon and bell notices; mistakes review mode; roomier header |
| 2026-11-11 | 22:14 | Delete any course (even AI / all of them); course-code dropdown fed by an Excel list the admin uploads; no-courses page |
| 2026-11-11 | 22:28 | Admin/doctor badges page, custom badges with notifications, purge-logs on course delete |
| 2026-11-11 | 22:37 | Main admin can change own password from the profile; no support button for the admin |
| 2026-11-11 | 22:43 | Course codes list: uploaded courses fill in names, new courses join the list, import button |
| 2026-11-11 | 22:58 | Evaluation page is for the main admin only (hidden from doctors) |
| 2026-11-11 | 23:01 | Exams page restructured into Questions / Settings / Results tabs (admin and doctors) |
| 2026-11-11 | 23:04 | Home shortcut tiles (admin/doctor and student) in a single row on every screen size |
| 2026-11-11 | 23:07 | Exams page adapts to the uploaded questions: no essay chip, essay settings only when essay questions exist |
| 2026-11-11 | 23:11 | Content page restructured into Lectures / Courses / Maintenance / Account tabs (admin and doctors) |
| 2026-11-11 | 23:15 | Exam-finished notifications no longer open the student's attempt (privacy) |
| 2026-11-11 | 23:17 | Exam settings reduced to two times: multiple choice and true/false (2-option questions); essay settings removed from the page |
| 2026-11-11 | 23:20 | Course picker on the Content and Exams pages (admin and doctors) |
| 2026-11-11 | 23:32 | Header exit button reads "Exit" followed by the signed-in name |
| 2026-11-11 | 23:37 | Remove "My account" tab from the Content page (password lives in the profile) |
| 2026-11-11 | 23:41 | Chat: direct messages on the site (by username), doctor/student Message button opens a chat, unread badge and notification |
| 2026-11-11 | 23:43 | Exams: "delete the question bank" moved from the Questions tab to Settings |
| 2026-11-11 | 23:51 | Opening the site link from outside (typed address, bookmark, shared link) always asks for a sign-in |
| 2026-11-12 | 00:13 | Study Studio: one student tab with a summary report, flashcards, quick quiz, terms table (+Excel), concept map, infographic, revision slides (+PPTX) and read-aloud, all built from the lecture slides |
| 2026-11-12 | 00:23 | Ready exam option, search-method explanations, Cairo date, remove all courses, delete account with password |
| 2026-11-12 | 00:34 | Studio: tidy mind map, stacked listen notes with EN/AR voice, practice merged into quiz, Exams/Progress/Materials moved into Studio hub |
| 2026-11-12 | 01:18 | Studio shelf (quiz, mind map, slide deck + exams/progress/materials), slide preview, Help page with editable FAQ, My courses in nav, hidden password-protected AI models page, remove home tiles |
| 2026-11-12 | 01:45 | Slate-blue palette, auto-evaluation of search models, questions follow-up, videos in Studio, live clock; stop tracking logs.xlsx |
| 2026-11-12 | 01:54 | Add Colab notebooks: search-model training/evaluation and lecture-image recognition (with executed outputs) |
| 2026-11-12 | 01:59 | Studio: remove slide deck, unify tile icons; course dropdown with icons (title only); floating Help on every page (public read, staff-only add) |
| 2026-11-12 | 02:02 | Optional free neural search method (fastembed, graceful fallback to Hybrid) |
| 2026-11-12 | 02:05 | README with screenshots, DEPLOY and HANDOVER guides |
| 2026-11-12 | 02:07 | Add Arabic project report (PDF) |
| 2026-11-12 | 02:25 | Professional project report (English for submission, Arabic copy) with screenshots, workflows and permissions |
| 2026-11-12 | 02:33 | Report: formal text-only cover, abstract, detailed contents, conclusion, appendices and references |
| 2026-11-12 | 02:44 | Doctor insights: unanswered questions, spaced-repetition reviews, students who need attention (daily notice + remind) |
| 2026-11-12 | 09:08 | Read text inside slide pictures (OCR), import Colab notebook results on the models page, improvement advice |
| 2026-11-12 | 09:29 | True/false detection, question-type counts, upload progress bar, new login page, confusion matrix for automatic evaluation, admins card, message buttons |
| 2026-11-12 | 09:36 | Top-bar quick search, remove students icon from the bar, remove doctors/students export links and the dice icon |
| 2026-11-12 | 09:36 | Keep the hidden models page out of the quick search |
| 2026-11-12 | 09:53 | Calm Academic look site-wide: Inter type, labelled pill nav with SVG icons, search pill, softer cards and buttons |
| 2026-11-12 | 09:54 | Limit the Calm Academic design to the top bar only |
| 2026-11-12 | 10:06 | Admin bar: search replaces Badges, language dropdown, calendar only on home as a large card, separate Admins card |
| 2026-11-12 | 10:16 | Slide results: drop repeated header/footer, slide pictures, structured text, best sentence with show more, grouping and quick answer |
| 2026-11-12 | 10:22 | Staff UI: calendar in the right column, only Support inbox button, themed language menu, Exams/Badges/Doctors as Content tabs (no numbers), course menu on Data page; remove stray test course data/MUL9 |
| 2026-11-12 | 10:28 | Login page fits the window; cache CSS/JS for a week with a version stamp |
| 2026-11-12 | 10:42 | Admins tab with name/username/password/permissions, tabs stay in the Content page, trio cards on admin home |
| 2026-11-12 | 10:49 | Auto-pick best search model, chat files + close chat, one-row top bar, remove language tooltip and exam count |
| 2026-11-12 | 10:57 | Consistency pass: opaque sticky bar, styled file pickers, no chat suggestions, cleaner staff chip, login polish |
| 2026-11-12 | 11:04 | Read ticks in chat, doctor username, registered users list to make admins |
| 2026-11-12 | 11:08 | Balanced admin/doctor home like the student home, centred menu in the bar for everyone |
| 2026-11-12 | 11:19 | Simpler login page and responsive layout for phone, tablet and laptop |
| 2026-11-12 | 11:35 | Clear message when the password is left empty on sign-in |
| 2026-11-12 | 11:53 | Move the privacy/who-can-sign-in note from the login page to Help |
| 2026-11-12 | 18:40 | Saved questions, study plan, announcements, weekly report and admin activity log |
| 2026-11-12 | 18:57 | Register steps (student/doctor), doctor requests, chat requests + block, no guest, select-all perms, badge creator, editable threshold |
| 2026-11-12 | 19:41 | Admin can delete registered students (one or many) with all their data |
| 2026-11-12 | 19:48 | Register: required university code, hints only when rule broken, mandatory doctor department shown to admin |
| 2026-11-12 | 19:56 | Back arrow, weekly report dashboard per course/doctor, direct Colab upload; bigger test sets, student query variants, more labelled questions, leak-free threshold tuning |
| 2026-11-12 | 20:01 | Weekly report: even course tiles, 2x2 totals on phones |
| 2026-11-12 | 20:02 | Data card: new dataset sizes; ignore slide image cache |
| 2026-11-12 | 20:05 | Help page title key; ignore runtime json files |
| 2026-11-12 | 20:10 | Final report PDF (docs/StudyMate_Final_Report.pdf), presentation numbers updated, old reports archived |
| 2026-11-12 | 20:30 | Ask with a photo: OCR (Tesseract, EN+AR) turns a picture of the question into text for the search and classifier |
| 2026-11-12 | 20:49 | Data vault (main admin only, own password): every person with his account, activity, chats and all uploaded files; Excel per person and for all; copies of photo questions kept |
| 2026-11-13 | 14:49 | Data vault: entry only from the main admin's profile; person page with summary, course filter, tabs and icons; course filter on the people list |
| 2026-11-14 | 03:17 | Danger zone: schedule the deletion of chosen data or the whole site (sentence, choice, 10-second warning, security code, 3/24 h waiting period, cancel, closed page) |
| 2026-11-14 | 13:37 | One look for the whole site: line icons instead of emoji, one search field (icon, clear button), one drop-down style, one chip/tab style for filters and tabs |
| 2026-11-14 | 14:11 | Design pass over the whole site: line icons for badges, notifications and quick search; one field style (Ask, chat, support, activity log, date and link fields); readable activity log; one empty-state block; quiz answers with letters and right/wrong animation; button ripple, card lift and sliding tab background; layout fixes (calendar month, studio list, header, one back button, phone cards) |
| 2026-11-14 | 14:28 | Start page: no 'Please sign in' message just for opening it; the message shows only when Sign in is pressed with empty fields |
| 2026-11-14 | 14:50 | Site visitors page (main admin): the 'Total site visits' card opens who visits — phone / tablet / laptop, system, browser, IP, country (inside or outside Egypt) and internet provider from the offline GeoIP2Fast database, busiest hours and the latest visits with search |
| 2026-11-14 | 20:12 | Logs move from Excel to SQLite; chat assistant (layer 1, free intent router) |
| 2026-11-15 | 19:21 | Header menus open above the page bars; the assistant keeps its conversation |
| 2026-11-15 | 19:41 | My files in the Study Studio; the assistant is now called Rafiq |
| 2026-11-15 | 20:11 | Seven Mechatronics courses with their training data, models and results; full README |
| 2026-11-15 | 20:57 | README: change log with the date and time of every change (Cairo time) |
| 2026-11-15 | 20:57 | README change log: date and time only (Cairo time), the change is added before each commit |
| 2026-11-16 | 12:47 | MAIN.md: master file of the whole project, with its Arabic illustrated PDF (docs/StudyMate_MAIN_AR.pdf) |
| 2026-11-16 | 13:15 | Exam countdown, exams close by themselves at time-up, studio quiz topped up from the question bank, daily backups for the site and every user |
| 2026-11-16 | 13:15 | Put back the AI-course files the test run had rewritten (passages, index, metrics) |
| 2026-11-16 | 15:07 | Twenty courses, stronger models (87.7 %), image model CNN + OCR (90 % of 140 lectures), Rafiq conversations page, visitors paging, UI fixes, licence and authorship |
| 2026-11-16 | 15:17 | Masar (مسار): new name, logo and Indigo Route palette across the site; licence-key gate |
| 2026-11-20 | 17:19 | Masar presentation, second Arabic PDF in the Masar brand and the demo video (student, doctor, admin) |
| 2026-11-20 | 17:47 | Take the Masar video, presentation and second Arabic PDF out of the repository |
| 2026-11-20 | 18:19 | Put the Masar presentation (36 slides), the animated demo video (Ahmed Hallawa) and the Arabic TA report (67 pages) back in the repository |
