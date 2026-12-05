# Masar demo video: script (5 minutes maximum)

**Rule of the competition:** the video must show a *working project*, not only the idea. Record the real site with the demo accounts (`scripts/seed_demo.py`), screen plus voice. Narration in English (Arabic on screen); keep every scene to its time. Record each scene separately and join them, so one mistake does not cost the whole take.

Before recording: sign in once with each account in a separate browser profile, set the exam date, close extra tabs, use the light theme at 125 % zoom, and turn the AI on in *Settings → AI models* (so layer 2 shows). Have the live agent evaluation table (`docs/AGENT_EVAL.md`) ready if it has been run.

| # | Time | Scene | What you do on screen | Narration (English) |
|---|---|---|---|---|
| 1 | 0:00–0:25 | The problem | Title card "Masar · Rafiq", then the student home page | "Students study alone at night, doctors only find out who is struggling at the exam, and stressed students rarely ask for help. Masar is a study platform led by Rafiq, an agent that works inside each course." |
| 2 | 0:25–1:15 | Grounded answers | As `demo.average` open CTRL, ask in Arabic: «يعني ايه Root Locus؟» then ask something outside the course | "Rafiq answers from the course's own slides and shows the source, lecture and slide. When the slides do not cover a question it says *not found in the course* instead of inventing an answer." |
| 3 | 1:15–2:05 | Agent in action | Say in the chat: «عندي امتحان كنترول بعد 5 أيام، ساعدني أذاكر». Show the steps (mastery, plan, calendar, quiz) and the plan with dates | "Here the agent decides what to do. It reads the student's real levels, builds a plan to the exam date, puts it in the calendar and prepares a quiz. These are tool calls, and every step is logged." |
| 4 | 2:05–2:30 | Works without a key | Switch layer 2 off (or show layer 1 label), type «ذكرني بالمذاكرة بكرة الساعة 5» | "Layer 1 is a small trained model that works with no external service: it understands Arabic, Egyptian dialect and Franco, and still sets reminders, exam dates and plans." |
| 5 | 2:30–3:30 | Care and safety | Open the Care tab, write «انا مضغوط جدا من الامتحانات»; show the warm reply; click the booking calendar and book Sunday 10:00. Then write a crisis phrase from a test account and show the hotline answer | "A stressed student can talk to Rafiq privately and book a human counsellor. If a message shows a real risk, fixed rules, not the model, alert the care team and the doctors and show the hotline. Safety never depends on an AI service being online." |
| 6 | 3:30–4:15 | Doctor and care dashboards | Sign in as `demo.doctor`: data page and *Students who need attention*; then `demo.admin`: Care dashboard with the booked session | "Doctors see the weakest topics and who needs attention before the exam. The care team sees who wrote, urgent cases, and tomorrow's sessions. Messages to students are drafts until the doctor approves." |
| 7 | 4:15–4:45 | Evidence | Show `docs/AGENT_GUARDS_EVAL.md` and the confusion matrix (care model page or `docs/CARE_MODEL.md`) | "We measured it. The layer 1 model, trained on real public datasets only, reaches 76 % accuracy over 16 classes, only 1 % of everyday messages are wrongly sent to care, and our safety rules pass all 111 test cases." |
| 8 | 4:45–5:00 | Close | Logo, site link, the line below | "Masar: an agent that helps students study, notices who is struggling, and connects them to a human when it matters." |

**Do not claim** more than the evidence: no "pilot results" (there is no pilot yet), no accuracy beyond the tables, and do not show a real student's name or a real crisis message. Use only the demo accounts.

**Checklist before export:** under 5:00; voice clear; every scene shows the real site; no password or API key visible (blur the AI models page key field); the site link in the last frame; export 1080p MP4.
