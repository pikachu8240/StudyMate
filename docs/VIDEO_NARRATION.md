# Masar competition video (v2): narration, English, 4:31

| Time | Scene | Narration |
|---|---|---|
| 0:00 | title | This is Masar. A study platform led by Rafiq, an AI agent that helps students study, helps doctors see who needs help, and connects stressed students to a human. |
| 0:11 | problem | Students study alone at night with questions nobody can answer. Doctors only discover who is struggling at the exam. Students under stress rarely ask for help. And generic chatbots answer from the internet, not from the course. Masar answers only from the course's own lectures. |
| 0:29 | roles | Masar has three workflows, one for each role: the student, the doctor, and the admin. Each role sees only its own space. |
| 0:38 | wf_student | The student signs in with a university code, chooses courses, then asks, practises, uses the study studio, and takes timed exams. Every answer feeds a mastery model. |
| 0:50 | s_home | The home page shows the weekly activity, the overall level, an exam countdown, and the topics to study next. |
| 0:57 | s_ask | Ask in Arabic or English. The answer comes only from the course slides, with the lecture and slide number. If the slides do not cover it, Masar says so instead of guessing. |
| 1:09 | s_progress | Practice questions come with hints and feed a mastery model: red, amber, or green for every topic. It decides what to study next, and brings weak topics back after one, three and seven days. |
| 1:22 | s_care | A private Care tab lets a student talk to Rafiq about stress, and book a one-hour session with a human counsellor. |
| 1:30 | wf_doctor | The doctor works only on their own courses: class data, students who need attention, and the drafts that Rafiq prepares for approval. |
| 1:38 | d_data | The data page shows the weakest topics, the mastery of every topic, and the students who need attention, with one click to remind them. |
| 1:47 | wf_admin | The admin manages courses, lectures, question banks, doctors, permissions, and the AI settings. |
| 1:54 | a_care | The care admin sees who wrote, what is urgent, and the booked sessions, with the student's own words and private notes. |
| 2:02 | rafiq_intro | Now the most important part: Rafiq, the agent. Every message passes through up to three layers, and guard rules check the answer before the student sees it. |
| 2:12 | layer0 | Layer zero is a set of fixed care rules, written for English, Arabic and Franco. It runs first, on every message, with no model and no key. If a student writes something that shows real risk, it alerts the care team and the course doctors and shows the hotline. An excuse goes to the doctor. Distress gets a warm reply and the counselling unit. Safety never depends on a service being online. |
| 2:37 | layer1 | Layer one is a text model that we trained ourselves, with sixteen classes, on about one hundred eighty thousand real messages from public datasets, in English and Arabic, plus phrases the admin teaches it. With no API key, it acts on its own: it sets reminders and exam dates, creates quizzes and study plans, messages the doctor, and finds the lecture that explains a concept. It reaches seventy six percent accuracy on unseen test data. |
| 3:04 | franco | Students often write Arabic in Latin letters, which we call Franco. Rafiq converts it to Arabic first, then understands it, so chat style writing works too. |
| 3:15 | layer2 | Layer two is an LLM agent, switched on with an API key: any open AI compatible model, or Claude. It does not just chat. It plans, calls a tool, reads the result, and plans again, as a tutor, a planner, or a monitor. It has limits: steps, a daily limit and a budget, it cannot change grades, and if it fails, layer one answers. |
| 3:37 | multi | For doctors, three agents work together. A monitor finds students who are falling behind, a planner builds each one a recovery plan, and a writer drafts a kind message. The doctor approves before anything is sent. |
| 3:52 | guard | After the model answers, guard rules check it. A content answer must cite a slide, otherwise it becomes: not found. A student can never see another student's data. And if layer two fails, layer one answers. |
| 4:06 | evidence | We measured what we built. Two hundred thirty eight automated tests pass, and our safety rules pass all one hundred eleven test cases. Masar serves five mechatronics courses today, and a staged plan takes it to many universities. |
| 4:21 | close | Thank you for watching. Masar: an agent that helps students study, notices who is struggling, and connects them to a human when it matters. |
