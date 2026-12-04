"""More team-written command phrases (round 4): Egyptian and plain Arabic + English ways to ask Rafiq for the things only Masar does
(a study plan for any course, a quiz, progress, an exam date, a reminder, a message to the doctor, a concept question).
These intents do not exist in public datasets, so they are written by the team; every feeling / sentiment class comes from real datasets."""
MORE4 = {
 "plan_request": {
  "ar": ["اعملي خطة مذاكرة لمادة {c} لمدة 5 ايام", "عايز جدول مذاكرة لمادة {c}", "رتبلي مذاكرة {c} في اسبوع", "قسملي المحاضرات اللي لسه ماذاكرتهاش على 10 ايام",
         "عاوز خطة للامتحان بتاع {c} حسب مستواي", "ظبطلي برنامج مذاكرة {c} من النهارده", "اعملي لي خطة تناسب مستواي في {c}", "مش عارف ابدأ منين في {c} رتبلي المذاكرة",
         "فاضل اسبوعين على {c} وزعلي المحاضرات", "عايز خطة مذاكرة تمشي مع مستواي", "نظملي وقتي للمذاكرة لحد الامتحان", "اعمل لي جدول 3 ايام لمراجعة {c}",
         "اديني خطة للمراجعة النهائية في {c}", "خطه مذاكره ل{c}", "ممكن خطة مذاكرة اسبوع واحد", "وزع عليا المحاضرات على ايام الاسبوع"],
  "en": ["make me a study plan for {c} for 5 days", "I need a revision schedule for {c}", "plan my study for {c} based on my level", "split the lectures I haven't studied over 10 days",
         "build me a one week plan for {c}", "organise my revision until the exam", "can you plan my studying for the next 3 days", "give me a final revision plan for {c}",
         "I don't know where to start with {c}, plan it for me", "create a study timetable for my weak lectures"],
 },
 "quiz_request": {
  "ar": ["اعملي امتحان على {c}", "عايز كويز في {c}", "اختبرني في {c}", "جهزلي امتحان تجريبي ل{c}", "عاوز اسئلة اتمرن بيها على {c}", "اعملي اختبار من المحاضرات اللي مذاكرتها",
         "اعملي امتحان 20 سؤال", "ابدأ لي كويز سريع", "عايز اجرب نفسي في {c}"],
  "en": ["make me an exam on {c}", "quiz me on {c}", "I want a practice test for {c}", "create a 20 question exam", "test me on what I studied", "give me a quick quiz"],
 },
 "progress_request": {
  "ar": ["مستواي عامل ازاي في {c}", "انا ماشي كويس في {c}", "ايه نقط ضعفي", "وريني تقدمي", "انا اضعف في انهي محاضرة", "كام في المية خلصت من {c}", "انا فين في المذاكرة"],
  "en": ["how am I doing in {c}", "what are my weak points", "show me my progress", "which lecture am I weakest in", "how much of {c} have I finished"],
 },
 "exam_date": {
  "ar": ["عندي امتحان {c} يوم 21/12", "امتحان {c} بعد اسبوع", "الامتحان بتاع {c} يوم 15 ديسمبر", "امتحاني يوم 10/1", "ميعاد امتحان {c} 20/12 الساعة 9"],
  "en": ["my {c} exam is on 21/12", "I have an exam on 15 December", "the {c} exam is next week", "exam on 10/1 at 9am"],
 },
 "reminder": {
  "ar": ["فكرني بامتحان {c} يوم 15/12", "ذكرني اراجع المحاضرة 3 بكرة", "نبهني قبل الامتحان بيوم", "فكرني ابعت الواجب الساعة 8", "حط لي تذكير بكرة الصبح اذاكر {c}", "فكرني بالكويز يوم الخميس"],
  "en": ["remind me about the {c} exam on 15/12", "remind me to revise lecture 3 tomorrow", "set a reminder the day before the exam", "remind me at 8pm to study {c}"],
 },
 "message_doctor": {
  "ar": ["ابعت رسالة لدكتور {c} وقله اني تعبان", "قول للدكتور اني مش هعرف احضر", "كلم دكتور {c} وقله عندي سؤال", "ابعتله اني هتأخر على المحاضرة", "بلغ دكتور {c} اني عيان النهاردة",
         "ارسل رساله للدكتور", "عايز ابعت للدكتور رسالة", "ابعت للدكتور ان عندي ظرف طارئ"],
  "en": ["send a message to the {c} doctor saying I'm sick", "tell the doctor I can't attend today", "message my {c} professor that I have a question", "let the doctor know I'll be late", "send the doctor a message"],
 },
 "study_question": {
  "ar": ["ايه هو قانون كيرشوف", "يعني ايه PID", "اشرحلي {c} ببساطة", "فين اتشرح موضوع {c} في المحاضرات", "ايه الفرق بين المحول والمقاوم", "عرفني الترانزستور"],
  "en": ["what is Kirchhoff's law", "explain a PID controller simply", "in which lecture is {c} explained", "what's the difference between a transistor and a diode"],
 },
}
