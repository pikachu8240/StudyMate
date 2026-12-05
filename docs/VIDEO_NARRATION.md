# Masar competition video: narration (English, 4:21)

| Time | Scene | Narration |
|---|---|---|
| 0:00 | title | This is Masar. A study platform led by Rafiq, an AI agent that helps students study, helps doctors see who needs help, and connects stressed students to a human. |
| 0:11 | problem | Students study alone at night with questions nobody can answer. Doctors only discover who is struggling at the exam. And students under stress rarely ask for help. Generic chatbots do not fix this: they answer from the internet, not from the course, and sometimes make things up. Masar answers only from the course's own lectures. |
| 0:32 | roles | Masar has three workflows, one for each role: the student, the doctor, and the admin. Each role sees only its own space. |
| 0:40 | wf_student | The student signs in with a university code and chooses courses. From the home page they can ask questions, practise with hints, use the study studio, and take timed exams. Every answer feeds a mastery model. |
| 0:55 | s_home | The home page shows the weekly activity, the overall level, an exam countdown, and the topics to study next. |
| 1:02 | s_ask | Ask a question in Arabic or English. The answer comes only from the course slides, with the lecture and slide number. If the slides do not cover it, Masar says so instead of guessing. |
| 1:15 | s_progress | Practice questions come with hints, and feed a mastery model: red, amber, or green for every topic. It decides what to study next, and brings weak topics back after one, three and seven days. |
| 1:28 | s_care | A private Care tab lets a student talk to Rafiq about stress, and book a one-hour session with a human counsellor. |
| 1:35 | wf_doctor | The doctor works only on their own courses. They see the class data, the students who need attention, and the drafts that Rafiq prepares for their approval. |
| 1:45 | d_data | The data page shows how the class uses the course: the weakest topics, the mastery of every topic, and a list of students who need attention, with one click to remind them. |
| 1:57 | wf_admin | The admin manages courses, lectures, question banks, doctors, permissions, and the AI settings. |
| 2:03 | a_care | A care admin sees who wrote, what is urgent, and the booked sessions, with the student's own words and private notes. |
| 2:11 | rafiq_intro | Now the most important part: Rafiq, the agent. Rafiq works in two layers, and a set of safety rules wraps both. |
| 2:19 | layer0 | Every message first meets layer zero: fixed care rules. If a student writes something that shows a real risk, the rules alert the care team and the course doctors, and show the hotline. No model is involved, so safety never depends on a service being online. |
| 2:36 | layer1 | Layer one is a small model that we trained ourselves, on about one hundred eighty thousand real messages from public datasets, in English and Arabic. It has sixteen classes, and reaches seventy six percent accuracy on unseen test data. It understands Arabic, Egyptian dialect, and Arabic typed in Latin letters. With no API key at all, it can set a reminder, save an exam date, message a doctor, create a quiz, or build a study plan. |
| 3:03 | layer2 | Layer two switches on when we connect an LLM with an API key: any open AI compatible model, or Claude. It does not just chat. It plans, calls a tool, looks at the result, and plans again. Its tools read the student's mastery, search the slides, build a plan, add it to the calendar, generate and grade a quiz, and message the student's doctor. |
| 3:25 | multi | For doctors, three agents work together. A monitor finds students who are falling behind, a planner builds each one a recovery plan, and a writer drafts a kind message. The doctor approves before anything is sent. |
| 3:39 | guard | After the model answers, guard rules check it. A content answer must cite a slide, otherwise it becomes: not found. A student can never see another student's data. And if layer two has no key or fails, layer one answers. |
| 3:55 | evidence | We measured what we built. Two hundred thirty eight automated tests pass, and our safety rules pass all one hundred eleven test cases. Masar serves five mechatronics courses in Arabic and English today, and a staged plan takes it from hundreds of students to many universities. |
| 4:13 | close | Masar: an agent that helps students study, notices who is struggling, and connects them to a human when it matters. |
