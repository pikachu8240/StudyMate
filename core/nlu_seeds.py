"""Seed messages for Rafiq's layer-1 understanding model (core/rafiq_nlu.py).

Each class has hand-written CORE messages in English (en), Egyptian / modern Arabic (ar) and Franco-Arabic (fr).
scripts/train_care_nlu.py grows them (openers, closers, typos, slot values) into a few thousand training messages.
The messages are written by the project team, NOT collected from real students - the report says so, and the model is meant to be
retrained on real (anonymised, consented) messages later.  Placeholders: {n} days, {c} course name.

CLASSES
  crisis          wants to die / hurt himself             -> warm reply + hotline + urgent alert to staff (never waits for a model)
  distress        sad, anxious, hopeless, lonely, burnt out -> warm reply + support unit / hotline
  sick_tired      body is unwell or worn out               -> ask what is wrong, offer to tell the doctor
  exam_stress     scared / pressured about exams or study  -> calm reply + offer a plan
  unmotivated     cannot start / lost motivation           -> small first step + offer a plan
  positive        happy, proud, passed, finished           -> celebrate
  plan_request    asks for a study plan                    -> builds the plan without a model (days and course read from the text)
  quiz_request    asks for a quiz / questions              -> opens practice
  progress_request how am I doing / my weak topics         -> opens progress
  exam_date       tells an exam date                       -> (handled by core/quick.py)
  study_question  asks about course content                -> slide search
  smalltalk       greetings, thanks, idioms that sound dark but are not (laughing to death ...)
  negative        everyday bad mood: upset, fed up, "مخنوق" (not clinical) -> warm reply the admin can edit   (added 4 Dec 2026)
  reminder        "remind me / فكرني" -> calendar event + notification (+ e-mail) on the day
  message_doctor  "send a message to my doctor" -> Rafiq writes to the course doctor in Chat
  off_topic       requests outside Masar (music, weather, food) -> polite "not something I do"
"""

CLASSES = ["crisis", "distress", "negative", "sick_tired", "exam_stress", "unmotivated", "positive", "plan_request", "quiz_request",
           "progress_request", "exam_date", "reminder", "message_doctor", "study_question", "smalltalk", "off_topic"]

SEEDS = {
    "crisis": {
        "en": ["I want to die", "I don't want to live anymore", "I'm thinking about killing myself", "I wish I could just disappear forever",
               "I can't go on, I want to end it all", "everyone would be better off without me", "I have been thinking about hurting myself",
               "I feel like ending my life", "there is no point in living", "I want to sleep and never wake up", "I am going to kill myself tonight",
               "life is not worth living for me", "I don't see any reason to stay alive", "I've been cutting myself again", "I'm planning to end my life",
               "I just want the pain to stop permanently", "I wish I was dead", "I think about suicide every day"],
        "ar": ["عايز اموت", "مش عايز اعيش", "بفكر انتحر", "نفسي اختفي من الدنيا خالص", "تعبت من الحياة ومش عايز اكمل", "الكل كان هيبقى احسن من غيري",
               "بفكر اذي نفسي", "حاسس ان الموت احسن من اللي انا فيه", "مفيش فايدة من حياتي", "نفسي انام ومصحاش تاني", "انا هقتل نفسي",
               "مفيش سبب يخليني اكمل", "كرهت حياتي ومش عايز اكمل فيها", "بجرح نفسي", "ناوي انهي حياتي", "عايز ارتاح من الدنيا للابد", "يا ريتني مت",
               "بفكر في الانتحار كل يوم", "مش قادر اكمل وعايز اخلص من كل حاجة", "خلاص قررت اني همشي من الدنيا"],
        "fr": ["3ayez a3mel fi nafsy 7aga", "3ayez amoot", "mesh 3ayez a3eesh", "bafakar antahar", "ya reteny mot", "ha2tol nafsy", "mafeesh fayda men 7ayaty",
               "ta3bt men el 7aya w 3ayez akhalas", "nafsy ekhtefy", "bafakar aazy nafsy"],
    },
    "distress": {
        "en": ["I feel so depressed lately", "I'm really anxious all the time", "I feel hopeless about everything", "I feel so alone, nobody understands me",
               "I'm burned out and can't cope anymore", "I have been crying every night", "I feel empty inside", "I'm having panic attacks",
               "I feel like a failure and I hate myself", "I'm overwhelmed and falling apart", "I can't stop overthinking and it's destroying me",
               "I feel worthless", "my mental health is really bad right now", "I'm so sad and I don't know why", "I feel numb and disconnected",
               "I can't breathe when I think about my future", "I feel like I'm drowning", "I'm so lonely at university", "everything feels too heavy for me",
               "I'm mentally exhausted and nothing helps"],
        "ar": ["انا مكتئب اوي الايام دي", "حاسس بقلق طول الوقت", "حاسس اني مفيش امل في اي حاجة", "حاسس بالوحدة ومفيش حد فاهمني", "انا منهار ومش قادر استحمل",
               "بعيط كل يوم بالليل", "حاسس بفراغ جواي", "جتلي نوبة هلع", "حاسس اني فاشل وبكره نفسي", "انا مخنوق ومش قادر اكمل", "مش بقدر اوقف تفكير وده بيدمرني",
               "حاسس اني ملوش قيمة", "نفسيتي زفت اوي", "حزين جدا ومش عارف ليه", "حاسس اني متبلد", "مش قادر اتنفس لما بفكر في مستقبلي",
               "حاسس اني بغرق", "وحيد اوي في الجامعة", "كل حاجة تقيلة عليا", "تعبان نفسيا ومفيش حاجة بتفرق", "انا زهقت ومحبط ومفيش حاجة بتفرحني",
               "الضغط النفسي هيجنني", "حاسس اني ضايع وملخبط", "صدري مقبوض من غير سبب"],
        "fr": ["ana mekta2eb awy", "ana ta3ban nafseyan", "ana makhnoo2 w mesh 2ader akaml", "7asess belwa7da", "nafseety zeft awy", "ana mohbat w yaess",
               "b3ayat kol youm", "ana manhar", "mesh 3arf eh elly beyhasal fya", "7asess eny meshta2 men el donia", "el dagt el nafsy hayegananny"],
    },
    "sick_tired": {
        "en": ["I'm sick today", "I have a fever and a headache", "I caught the flu", "I'm exhausted, I barely slept this week", "my stomach hurts really badly",
               "I have a cold and I feel terrible", "I'm in the hospital", "I have a migraine", "I feel dizzy and weak", "I got food poisoning",
               "I am so tired I can't focus", "I'm not feeling well", "my back hurts and I can't sit to study", "I have a terrible sore throat",
               "I'm unwell and can't come to the lecture"],
        "ar": ["انا تعبان النهاردة", "عندي سخونية وصداع", "اخدت برد جامد", "انا مرهق ومنمتش الاسبوع ده", "بطني بتوجعني اوي", "عيان ومش قادر اقوم",
               "انا في المستشفى", "عندي صداع نصفي", "دايخ وحاسس بضعف", "اتسممت من الاكل", "تعبان ومش قادر اركز", "حاسس اني مش كويس", "ضهري بيوجعني ومش قادر اذاكر",
               "عندي التهاب في الزور", "انا مريض ومش هقدر احضر المحاضرة", "انا تعبان", "انا تعبانة شوية", "مرهق جدا"],
        "fr": ["ana 3ayan", "3andy so5ooneya w so3a", "akhadt bard", "ana ta3ban", "batny betwga3ny", "ana fel mostashfa", "3andy so2aa3", "dayekh w ta3ban",
               "mesh ma3aya sa7a", "ana 3ayan w mesh ha2dar a7dar"],
    },
    "exam_stress": {
        "en": ["I'm so stressed about the exam", "I'm scared I will fail my finals", "I have too much to study and not enough time", "my exam is in two days and I know nothing",
               "I panic every time I open the book", "I get so nervous before tests", "I feel under so much pressure from exams", "I'm afraid I'll forget everything in the exam",
               "the midterm is killing me with stress", "I have three exams this week and I'm freaking out", "I can't handle the pressure of studying",
               "what if I fail the course", "I'm worried about my grades", "I keep blanking during practice exams"],
        "ar": ["انا متوتر اوي من الامتحان", "خايف اسقط في الفاينل", "عندي مذاكرة كتير والوقت قليل", "الامتحان بعد يومين ومش عارف حاجة", "بتوتر كل ما افتح الكتاب",
               "بتوتر قبل الامتحانات", "ضغط الامتحانات عليا كبير", "خايف انسى كل حاجة في الامتحان", "الميدترم مضغوطني جدا", "عندي تلات امتحانات الاسبوع ده وانا منهار",
               "مش قادر استحمل ضغط المذاكرة", "ايه لو سقطت في المادة", "قلقان على درجاتي", "بنسى كل حاجة وانا بحل امتحانات تجريبية", "انا مضغوط من المذاكرة"],
        "fr": ["ana metwatar awy men el emt7an", "khayef asa2ot", "3andy mozakra kteer w el wa2t 2alil", "el emt7an ba3d youmeen w mesh 3aref 7aga",
               "ana madghoot men el mozakra", "batwatar abl el emt7anat", "khayef ansa kol 7aga", "ana 2alqan 3ala daragaty"],
    },
    "unmotivated": {
        "en": ["I don't feel like studying at all", "I can't make myself start studying", "I keep procrastinating", "I have no motivation anymore",
               "I open the book and just stare at it", "I don't know where to start", "I'm lazy today and can't focus", "I've lost interest in my courses",
               "I waste hours on my phone instead of studying", "nothing motivates me to study", "I have no energy to study", "I keep putting it off until the last day"],
        "ar": ["مش قادر ابدا اذاكر", "مفيش دافع اذاكر", "بسوّف كل يوم", "فقدت الحماس خالص", "بفتح الكتاب وبقعد اتفرج عليه", "مش عارف ابدا منين", "كسلان النهاردة ومش بركز",
               "فقدت اهتمامي بالمواد", "بضيع ساعات على الموبايل بدل المذاكرة", "مفيش حاجة بتحفزني اذاكر", "مفيش طاقة للمذاكرة", "بأجل المذاكرة لاخر يوم", "مش عارف اذاكر",
               "مفيش مزاج للمذاكرة"],
        "fr": ["mesh 2ader abda2 azaker", "mafeesh dafe3 azaker", "basawef kol youm", "mesh 3aref abda2 menen", "kaslan awy", "mafeesh mazag lel mozakra", "mesh 3aref azaker"],
    },
    "positive": {
        "en": ["I'm so happy today", "I passed the exam!", "I finished all my lectures", "I got a great grade", "I feel really proud of myself", "today was a great day",
               "I solved all the practice questions correctly", "I'm feeling motivated and ready", "I'm excited for the semester", "I'm doing much better now",
               "I understood the whole chapter finally", "I'm in a great mood"],
        "ar": ["انا مبسوط اوي النهاردة", "نجحت في الامتحان", "خلصت كل المحاضرات", "جبت درجة حلوة", "انا فخور بنفسي", "النهاردة يوم جميل", "حليت كل الاسئلة صح",
               "حاسس اني متحمس وجاهز", "متحمس للترم", "انا احسن بكتير دلوقتي", "فهمت الشابتر كله اخيرا", "مزاجي رايق جدا", "انا سعيد", "الحمد لله خلصت المراجعة"],
        "fr": ["ana mabsoot awy", "ngaht fel emt7an", "khalast kol el mo7adrat", "gebt daraga 7elwa", "ana fakhoor b nafsy", "ana sa3eed", "el 7amdolellah khalast",
               "fehemt el chapter kolo"],
    },
    "plan_request": {
        "en": ["make me a study plan for {n} days for {c}", "I need a study plan for {c}", "plan my revision for {c} over {n} days", "can you build me a schedule to study {c}",
               "create a {n} day plan for {c}", "help me organise my study time for {c}", "give me a timetable for {n} days", "I want a plan to prepare for {c}",
               "set up a revision schedule for {c} before the exam", "organise my week of study", "make a plan for all my courses", "what should I study this week, plan it for me"],
        "ar": ["اعملي خطة مذاكرة لمدة {n} ايام لمادة {c}", "محتاج خطة مذاكرة لمادة {c}", "نظملي مراجعة {c} على {n} ايام", "ممكن تعملي جدول مذاكرة {c}",
               "اعمل خطة {n} ايام ل {c}", "ساعدني انظم وقت مذاكرتي ل {c}", "هاتلي جدول لمدة {n} ايام", "عايز خطة اجهز بيها لمادة {c}", "نظملي جدول المراجعة قبل الامتحان ل {c}",
               "نظملي اسبوع المذاكرة", "اعملي خطة لكل موادي", "اذاكر ايه الاسبوع ده نظملي", "اعمل لي خطة مذاكرة", "نظم لي خطه دراسيه لمده {n} ايام"],
        "fr": ["e3melly khetet mozakra le modet {n} ayam le {c}", "me7tag khetta lel {c}", "nazemly mo3'ara3a {c}", "e3melly gadwal mozakra {c}", "3ayez khetta agahez beha {c}",
               "nazemly el esbo3 beta3y", "e3melly khetta le kol mawady"],
    },
    "quiz_request": {
        "en": ["give me a quiz on {c}", "test me on the last lecture", "I want practice questions for {c}", "can you quiz me", "make me 5 questions about {c}",
               "let me practice with some MCQs", "generate a mock test for {c}", "ask me questions to check my understanding"],
        "ar": ["اديني كويز في {c}", "اختبرني في المحاضرة الاخيرة", "عايز اسئلة تدريب لمادة {c}", "ممكن تعملي كويز", "اعملي 5 اسئلة عن {c}", "خليني اتدرب على اسئلة اختيار من متعدد",
               "اعملي امتحان تجريبي ل {c}", "اسألني اسئلة اشوف فاهم ولا لا", "هاتلي كويز"],
        "fr": ["edeeny quiz fel {c}", "ekhtebarny fel mo7adra el a5eera", "3ayez as2ela tadreeb", "e3melly quiz", "e3melly 5 as2ela 3an {c}", "as2alny as2ela"],
    },
    "progress_request": {
        "en": ["how am I doing in {c}", "what are my weakest topics", "show me my progress", "what's my level in {c}", "which lectures should I review",
               "am I ready for the exam", "show my mastery levels", "where am I falling behind"],
        "ar": ["انا ماشي ازاي في {c}", "ايه اضعف المواضيع عندي", "وريني تقدمي", "مستواي ايه في {c}", "اراجع انهي محاضرات", "انا جاهز للامتحان", "وريني مستوياتي",
               "انا متاخر في ايه", "مستواي عامل ازاي"],
        "fr": ["ana mashy ezay fel {c}", "eh ad3af el mawadee3 3andy", "weriny ta2adomy", "mostawaya eh fel {c}", "arage3 anhy mo7adrat", "ana gaheez lel emt7an"],
    },
    "exam_date": {
        "en": ["I have an exam on 10/12", "my {c} midterm is on 5/1", "the final is in {n} days", "exam on the 20th of December, add it to my calendar", "put my {c} exam on 15-12 in the calendar",
               "I have a quiz after {n} days", "my exam date is 2026-12-30"],
        "ar": ["عندي امتحان يوم 10/12", "ميدترم {c} يوم 5/1", "الفاينل بعد {n} ايام", "الامتحان يوم 20 شهر 12 ضيفه في التقويم", "حط امتحان {c} يوم 15-12 في التقويم",
               "عندي كويز بعد {n} ايام", "موعد امتحاني 2026-12-30"],
        "fr": ["3andy emt7an yoom 10/12", "midterm {c} yoom 5/1", "el final ba3d {n} ayam", "7ot emt7an {c} yoom 15-12 fel calendar", "3andy quiz ba3d {n} ayam"],
    },
    "study_question": {
        "en": ["what is a PID controller", "explain the 8051 timers", "how does a transistor work", "what is the difference between a latch and a flip flop", "define root locus",
               "explain Kirchhoff's laws", "what is forward kinematics", "how does a Karnaugh map simplify logic", "what does the transfer function represent",
               "explain the Jacobian matrix in robotics", "what is a PLC scan cycle", "how do I read a Bode plot"],
        "ar": ["يعني ايه متحكم PID", "اشرحلي تايمرات 8051", "الترانزستور بيشتغل ازاي", "ايه الفرق بين الlatch والfliP flop", "عرفلي root locus", "اشرحلي قوانين كيرشوف",
               "يعني ايه forward kinematics", "خريطة كارنو بتبسط الدوال ازاي", "الtransfer function بتمثل ايه", "اشرحلي المصفوفة Jacobian في الروبوتات",
               "يعني ايه scan cycle في الPLC", "اقرا Bode plot ازاي"],
        "fr": ["yaany eh PID controller", "ishra7ly el 8051 timers", "el transistor beyeshtaghal ezay", "eh el far2 been latch w flip flop", "3araf root locus", "ishra7ly Kirchhoff"],
    },
    "smalltalk": {
        "en": ["hello", "hi Rafiq", "good morning", "thanks a lot", "thank you so much", "you're helpful", "bye", "see you tomorrow", "who are you", "what can you do",
               "I'm dying of laughter", "this meme is killing me", "I'm dying to see the results", "that exam question killed me haha", "I'm starving", "lol that's funny",
               "I'm so bored", "how are you today", "this homework is a joke"],
        "ar": ["اهلا", "السلام عليكم", "صباح الخير", "شكرا جدا", "متشكر اوي", "انت مفيد", "مع السلامة", "اشوفك بكرة", "انت مين", "بتعمل ايه",
               "هموت من الضحك", "الميم ده موتني ضحك", "هموت من الجوع", "هموت واعرف النتيجة", "سؤال الامتحان ده موتني هههه", "ازيك النهاردة", "انا زهقان شوية", "الواجب ده هزار",
               "يا عم هموت من النوم"],
        "fr": ["ahlan", "salam 3alaykom", "sabah el 5eer", "shokran awy", "mate2ader", "enta mofeed", "ma3 el salama", "enta meen", "hamoot men el do7k", "hamoot men el go3",
               "ezayak"],
    },
}

OPENERS = {
    "en": ["", "", "", "hey, ", "honestly ", "Rafiq, ", "to be honest, ", "um ", "well "],
    "ar": ["", "", "", "يا رفيق ", "بصراحة ", "والله ", "طيب ", "اصل ", "يعني "],
    "fr": ["", "", "", "ya rafeek ", "bsara7a ", "wallahy ", "tayeb "],
}
CLOSERS = {
    "en": ["", "", "", " please", " lately", " right now", " today", " :(", " ..."],
    "ar": ["", "", "", " من فضلك", " الفترة دي", " دلوقتي", " النهاردة", " :(", " ..."],
    "fr": ["", "", "", " plz", " delwa2ty", " el youm", " ..."],
}
COURSES = {"en": ["CTRL", "ROBO", "control systems", "robotics", "digital logic", "circuits", "PLC", "AI"],
           "ar": ["CTRL", "ROBO", "التحكم", "الروبوتات", "المنطق الرقمي", "الدوائر", "الذكاء الاصطناعي"],
           "fr": ["CTRL", "ROBO", "el ta7akom", "el robot", "el dawa2er"]}


# ---- second batch of core messages (widens the wording the model has seen)
MORE = {
    "crisis": {
        "en": ["I can't take it anymore and I want to die", "I don't want to be here anymore", "I wish I never woke up", "I keep thinking everyone would be happier if I was gone",
               "I want to hurt myself to feel something", "I'm done with life", "I have a plan to end my life", "death feels like the only way out", "I just want to disappear and never come back",
               "no one would even notice if I was gone", "I took too many pills on purpose", "I want it all to be over for good", "I don't deserve to live", "I hate living so much I want to stop existing",
               "I'm tired of being alive", "I feel like the world is better without me", "I've written goodbye messages to my family", "I stand on the roof and think about jumping"],
        "ar": ["مبقتش قادر استحمل وعايز اموت", "مش عايز ابقى موجود", "يا ريتني ما صحيت", "بفكر ان الكل هيبقى مبسوط لو مشيت", "عايز اجرح نفسي علشان احس بحاجة", "زهقت من الحياة خلاص",
               "عندي خطة انهي بيها حياتي", "الموت حاسس انه الحل الوحيد", "عايز اختفي ومرجعش تاني", "محدش هيحس لو مشيت", "خدت حبوب كتير عن قصد", "عايز كل حاجة تنتهي للابد", "مستاهلش اعيش",
               "بكره الحياة لدرجة اني عايز ابطل اكون موجود", "تعبت من وجودي", "حاسس ان الدنيا احسن من غيري", "كتبت رسايل وداع لاهلي", "بقف في السطح وبفكر ارمي نفسي",
               "مش عايز اصحى بكرة", "نفسي ارتاح بالموت"],
        "fr": ["mesh 2ader astahmel w 3ayez amoot", "mesh 3ayez ab2a mawgood", "ya reteny ma se7ety", "bafakar el kol hayeb2a mabsoot lw meshet", "zaheqt men el 7aya khalas",
               "3andy khetta ahy beha 7ayaty", "3ayez akhtefy w marga3sh", "mesh 3ayez a7a bokra", "nafsy aretah bel mot", "bafakar armi nafsy"],
    },
    "positive": {
        "en": ["I aced the quiz", "I finally got my study routine working", "my grades are improving", "I feel confident about the exam", "I helped a friend understand the lecture and felt great",
               "I completed my plan for the week", "I'm so relieved the exam is over and it went well", "I finished the lab report early", "life is good right now", "I feel ready for tomorrow"],
        "ar": ["جبت درجة كاملة في الكويز", "اخيرا نظمت مذاكرتي", "درجاتي بتتحسن", "حاسس بثقة في الامتحان", "ساعدت صاحبي يفهم المحاضرة وحسيت بسعادة", "خلصت خطة الاسبوع",
               "مرتاح اوي ان الامتحان خلص وعدى كويس", "خلصت تقرير المعمل بدري", "الحياة حلوة دلوقتي", "حاسس اني جاهز لبكرة"],
        "fr": ["gebt el daraga el kamla fel quiz", "akheran nazemt mozakrety", "daragaty betet7asan", "7asess beth2a fel emt7an", "khalast khetet el esbo3", "el 7aya 7elwa delwa2ty"],
    },
    "sick_tired": {
        "en": ["I haven't slept properly in days and I'm wrecked", "I have a very high temperature", "I need to see a doctor, I feel awful", "my chest hurts when I breathe", "I'm so sleepy I keep dozing off in lectures",
               "I strained my back at the gym and can't move", "I have an infection", "I have a bad toothache", "my eyes hurt from studying all night", "I feel faint and sweaty"],
        "ar": ["مبنامش كويس من ايام وانا مدمر", "عندي حرارة عالية اوي", "لازم اروح لدكتور انا تعبان اوي", "صدري بيوجعني وانا بتنفس", "نعسان لدرجة اني بنام في المحاضرات",
               "شديت ضهري في الجيم ومش قادر اتحرك", "عندي التهاب", "عندي وجع سنان جامد", "عيني بتوجعني من المذاكرة طول الليل", "حاسس اني هقع وبعرق"],
        "fr": ["mabnamsh kwayes men ayam", "3andy 7arara 3alya awy", "lazem arou7 doctor ana ta3ban", "sedry beywga3ny", "na3san awy", "3andy wag3 sennan", "3eny betwga3ny"],
    },
    "progress_request": {
        "en": ["how far along am I with my revision", "what should I focus on next", "which topic am I worst at", "give me a summary of my results", "tell me my score so far", "how many questions have I solved",
               "show my weak lectures in {c}", "am I on track for my goal", "what is my average level"],
        "ar": ["انا وصلت لفين في المراجعة", "اركز على ايه بعد كده", "انهي موضوع انا اضعف فيه", "لخصلي نتايجي", "قولي درجتي لحد دلوقتي", "حليت كام سؤال", "وريني المحاضرات الضعيفة في {c}",
               "انا ماشي صح في هدفي", "متوسط مستواي كام"],
        "fr": ["ana wasalt lefen fel moraga3a", "arkez 3ala eh ba3d keda", "anhy mawdoo3 ana ad3af feh", "lakhasly nata2egy", "ana mashy sa7 fe hadafy"],
    },
    "quiz_request": {
        "en": ["quiz me on lecture 3", "send me 10 multiple choice questions", "I want to practise for the midterm", "drill me on the weak topics", "test my knowledge of {c}"],
        "ar": ["اختبرني في المحاضرة 3", "ابعتلي 10 اسئلة اختيار من متعدد", "عايز اتدرب للميدترم", "دربني على المواضيع الضعيفة", "اختبر معلوماتي في {c}"],
        "fr": ["ekhtebarny fel mo7adra 3", "ab3atly 10 as2ela", "3ayez atdarab lel midterm", "darrabny 3ala el mawadee3 el da3eefa"],
    },
}
for _c, _langs in MORE.items():
    for _l, _items in _langs.items():
        SEEDS[_c][_l].extend(_items)


# ---- third batch (2 Dec 2026): 1,000+ distinct core messages in total
from core.nlu_seeds2 import MORE2 as _MORE2          # noqa: E402
for _c, _langs in _MORE2.items():
    for _l, _items in _langs.items():
        SEEDS[_c][_l].extend(_items)

# ---- fourth batch (4 Dec 2026): classes added with the real-data model (negative, reminder, message_doctor, off_topic)
from core.nlu_seeds3 import MORE3 as _MORE3          # noqa: E402
for _c, _langs in _MORE3.items():
    for _l, _items in _langs.items():
        SEEDS.setdefault(_c, {}).setdefault(_l, []).extend(_items)

# ---- fifth batch (4 Dec 2026): more Egyptian / plain Arabic + English command phrases (plan, quiz, progress, exam date, reminder, message doctor, concept)
from core.nlu_seeds4 import MORE4 as _MORE4          # noqa: E402
for _c, _langs in _MORE4.items():
    for _l, _items in _langs.items():
        SEEDS.setdefault(_c, {}).setdefault(_l, []).extend(_items)
