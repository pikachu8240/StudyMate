"""Fourth batch of team-written core messages (4 Dec 2026) for the classes added with the real-data model:
negative (everyday bad mood, not clinical), reminder, message_doctor, off_topic - plus Egyptian / Franco commands
that no public dataset has ("make me a quiz", "remind me", "tell the doctor").  The feelings themselves now come mostly from REAL
datasets (data/care_model/real_corpus.csv, built by scripts/build_real_corpus.py); these phrases only cover the app's own commands
and Franco, and are marked source=team in every report."""

MORE3 = {
 "negative": {
  "en": ["I'm in a bad mood today", "I feel down", "I'm upset", "I'm so annoyed right now", "today was awful", "I'm fed up", "I feel sad today",
         "ugh, everything went wrong today", "I'm really frustrated", "I'm not in the mood for anything", "I had a terrible day", "I'm angry at everyone"],
  "ar": ["انا مخنوق", "انا متضايق", "انا زعلان", "مزاجي وحش النهاردة", "يومي كان زفت", "انا قرفان", "انا مضايق من كل حاجة", "انا حزين شوية",
         "حاسس اني مخنوق النهاردة", "انا مش طايق حد", "النهاردة يوم وحش", "انا مدايق", "مزاجي مش حلو", "انا متنرفز", "زهقت من كل حاجة النهاردة", "انا مكتئب شوية النهاردة"],
  "fr": ["ana ma5no2", "ana makhnoo2", "ana mdaye2", "ana za3lan", "mazagy wahesh el naharda", "yomy kan zeft", "ana 2arfan", "ana mesh tayeq 7ad", "ana 7azeen shwaya",
         "el naharda youm wehesh", "ana mitnarfez", "zehe2t men kol 7aga"],
 },
 "reminder": {
  "en": ["remind me about the CTRL exam on 21/12", "remind me tomorrow to study", "set a reminder for my quiz on Monday", "add a reminder to revise lecture 3",
         "remind me to submit the assignment on Thursday", "don't let me forget the lab on 15/12", "send me a reminder before the final"],
  "ar": ["فكرني ان في امتحان يوم 21/12", "فكرني بكرة اذاكر", "ابقى فكرني بالكويز يوم الاتنين", "حطلي تذكير اراجع المحاضرة 3", "فكرني اسلم الاسايمنت يوم الخميس",
         "متخلنيش انسى المعمل يوم 15/12", "ابعتلي تذكير قبل الفاينل", "نبهني قبل الامتحان بيوم", "فكرني على الايميل ان في امتحان يوم 20/12", "ذكرني اذاكر الفصل التاني"],
  "fr": ["fakarny en fe emt7an yom 21/12", "fakarny bokra a3zakr", "fakarny bel quiz yom el etnen", "7otely reminder araga3 el mo7adra 3", "ma tkhalinish ansa el lab"],
 },
 "message_doctor": {
  "en": ["send a message to the CTRL doctor that I'm sick today", "tell my doctor I will be late", "message the embedded systems doctor for me",
         "write to the doctor that I can't attend the lab", "email my professor that I have a question about lecture 4", "can you tell the doctor I missed the quiz"],
  "ar": ["ابعت رسالة لدكتور الكنترول اني تعبان النهاردة", "قول للدكتور اني هتاخر", "ابعت للدكتور بتاع الامبيدد", "ابعت مسج للدكتور اني مش هقدر احضر المعمل",
         "ابعت للدكتور ان عندي سؤال في المحاضرة 4", "بلغ الدكتور اني فاتني الكويز", "ابعتلي رسالة للدكتور وقوله الظرف", "كلم الدكتور بالنيابة عني", "ابعت ايميل للدكتور"],
  "fr": ["eb3at resala le doctor el control eny ta3ban", "2ool lel doctor eny hat2a5ar", "eb3at lel doctor beta3 el embedded", "eb3at msg lel doctor eny mesh ha2dar a7dar",
         "kalem el doctor badaly"],
 },
 "off_topic": {
  "en": ["play some music", "what's the weather tomorrow", "order me a pizza", "book me a taxi", "what's the latest football news"],
  "ar": ["شغلي اغنية", "الجو عامل ايه بكرة", "اطلبلي بيتزا", "احجزلي اوبر", "ايه اخبار الماتش"],
  "fr": ["sha3'alli oghnya", "el gaw 3amel eh bokra", "otlobly pizza", "e7gezly uber"],
 },
 "quiz_request": {
  "ar": ["اعملي امتحان على CTRL", "اعملي كويز 10 اسئلة", "عايز امتحان تجريبي", "اعملي اختبار على المحاضرات اللي مذاكرتهاش", "امتحني في الامبيدد"],
  "en": ["make me an exam on CTRL", "create a 10 question quiz", "I want a practice exam", "test me on the lectures I haven't studied"],
  "fr": ["e3melly emt7an 3ala CTRL", "e3melly quiz 10 as2ela", "3ayez emt7an tagreeby"],
 },
}
