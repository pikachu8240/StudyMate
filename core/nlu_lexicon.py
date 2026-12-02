"""Feeling / state WORDS for Rafiq's layer-1 model, in English, Arabic and Franco, plus the sentence frames they are put into.
Each word becomes several training messages ("I feel {w}", "انا {w}", "ana {w}"), and each word is its own group in the grouped cross-validation,
so the report measures how well the model handles words it was NOT trained on.  Written by the project team (not real student data)."""

LEXICON = {
    "distress": {
        "en": ["depressed", "hopeless", "anxious", "lonely", "empty", "worthless", "numb", "broken", "lost", "helpless", "miserable", "crushed", "heartbroken", "overwhelmed",
               "desperate", "isolated", "trapped", "drained emotionally", "hurt", "devastated", "unloved", "defeated", "traumatised", "paranoid", "restless inside",
               "full of dread", "sad all the time", "on the edge", "in deep sadness", "mentally broken"],
        "ar": ["مكتئب", "يائس", "قلقان", "وحيد", "فاضي من جوا", "ملوش قيمة", "متبلد", "مكسور", "ضايع", "عاجز", "تعيس", "محطم", "مجروح", "منهار", "مخنوق", "حزين جدا", "مهموم", "مقهور",
               "مكسور الخاطر", "حاسس بالضياع", "قلبي تقيل", "خايف من كل حاجة", "مش لاقي اي امل", "مفيش حد جنبي", "مدمر نفسيا", "متعب نفسيا", "حاسس بالذنب", "مهزوم", "ضعيف نفسيا", "عندي كآبة"],
        "fr": ["mekta2eb", "yaess", "2alqan", "wa7eed", "faregh men gowa", "meksoor", "daye3", "3aguz", "ta3ees", "mo7attam", "ma2hoor", "makhnoo2", "7azeen awy", "manhar",
               "mad3oof nafseyan", "mohbat", "7asess bel donb", "khayef men kol 7aga", "mafeesh amal", "alby te2eel"],
    },
    "sick_tired": {
        "en": ["sick", "ill", "feverish", "dizzy", "nauseous", "exhausted", "weak", "sore", "congested", "coughing", "wheezing", "shivering", "bedridden", "dehydrated", "in pain",
               "drained physically", "sleepless", "having chills", "running a temperature", "throwing up", "burning up", "achy", "faint", "hoarse", "stuffed up"],
        "ar": ["مريض", "عيان", "عندي حمى", "دايخ", "عندي غثيان", "مرهق", "ضعيف", "جسمي مكسر", "مسدود", "بكح", "بتنفس بصعوبة", "بترعش", "ملازم السرير", "عندي جفاف", "بتوجع",
               "مفيش نوم", "عندي رعشة", "درجة حرارتي عالية", "برجّع", "جسمي بيحرق", "عندي الم", "هيغمى عليا", "صوتي راح", "انفي مسدود", "عندي اسهال"],
        "fr": ["3ayan", "mareed", "3andy so5ooneya", "dayekh", "3andy ghasayan", "mer-hak", "da3eef", "gesmy mokassar", "bak7", "bator3ash", "fel sereer", "3andy gafaf", "betw2a3ny",
               "mafeesh nom", "3andy 2a2sha3reera", "baraga3", "7arara 3alya"],
    },
    "exam_stress": {
        "en": ["nervous", "stressed", "panicking", "scared", "terrified", "worried", "freaking out", "under pressure", "afraid", "tense", "uneasy", "frightened", "pressured",
               "overloaded", "swamped", "behind schedule", "unprepared", "blanking", "choking under pressure", "sweating", "shaking", "on edge", "dreading", "anxious about results"],
        "ar": ["متوتر", "مضغوط", "في حالة ذعر", "خايف", "مرعوب", "قلقان", "هتجنن", "تحت ضغط", "متضايق", "متشنج", "مش مرتاح", "خايف جدا", "مختنق من الضغط", "غرقان", "متاخر في المذاكرة",
               "مش جاهز", "بنسى كل حاجة", "ايدي بترعش", "بعرق", "مرعوب من النتيجة", "تعبان من الضغط", "حاسس اني مش هلحق", "قلقان من النتيجة"],
        "fr": ["metwatar", "madghoot", "khayef", "mar3oob", "2alqan", "hatgannen", "ta7t dagt", "metkhane2", "ghar2an", "met2akhar", "mesh gaheez", "bansa kol 7aga", "bat3ar2",
               "khayef men el natega"],
    },
    "unmotivated": {
        "en": ["lazy", "unmotivated", "bored", "distracted", "procrastinating", "uninterested", "unfocused", "sluggish", "apathetic", "stuck", "tired of studying", "fed up with studying",
               "not in the mood", "lacking energy", "disinterested", "wasting time", "scrolling instead of studying", "dragging my feet"],
        "ar": ["كسلان", "مفيش دافع", "زهقان", "مشتت", "بسوّف", "مش مهتم", "مش مركز", "خامل", "فاقد الشغف", "عالق", "زهقت من المذاكرة", "مليت من المذاكرة", "مش مزاجي",
               "مفيش طاقة", "مش فارق معايا", "بضيع وقتي", "قاعد على الموبايل بدل المذاكرة", "بجر رجلي"],
        "fr": ["kaslan", "mafeesh dafe3", "zah2an", "meshatet", "basawef", "mesh mohtam", "mesh merakkez", "khamel", "3alle2", "zahe2t men el mozakra", "mesh mazagy", "mafeesh ta2a"],
    },
    "positive": {
        "en": ["happy", "proud", "excited", "relieved", "thrilled", "grateful", "motivated", "confident", "cheerful", "delighted", "great", "fantastic", "energetic", "optimistic",
               "satisfied", "joyful", "pumped", "ready", "calm and focused", "on top of the world", "very good", "amazing"],
        "ar": ["مبسوط", "فخور", "متحمس", "مرتاح", "سعيد جدا", "ممتن", "عندي دافع", "واثق", "فرحان", "مسرور", "تمام", "رائع", "نشيط", "متفائل", "راضي", "مبتهج", "جاهز", "هادي ومركز",
               "في قمة السعادة", "كويس جدا", "عظيم", "الحمد لله احسن"],
        "fr": ["mabsoot", "fakhoor", "metha-mes", "mertae7", "sa3eed", "momtan", "3andy dafe3", "wathe2", "farhan", "tamam", "ra2e3", "nasheet", "mutafae2el", "ra2ee", "gaheez", "kwayes awy"],
    },
}

FRAMES = {
    "distress": {"en": ["I feel {w}", "I'm so {w}", "I am {w} lately", "feeling {w} and I don't know what to do", "I've been {w} for weeks"],
                 "ar": ["انا {w}", "حاسس اني {w}", "بقيت {w} الفترة دي", "انا {w} ومش عارف اعمل ايه", "{w} من فترة"],
                 "fr": ["ana {w}", "7asess eny {w}", "ana {w} el fatra di"]},
    "sick_tired": {"en": ["I'm {w}", "I feel {w} today", "I am {w} and can't study", "I've been {w} since yesterday"],
                   "ar": ["انا {w}", "حاسس اني {w} النهاردة", "انا {w} ومش قادر اذاكر", "من امبارح و انا {w}"],
                   "fr": ["ana {w}", "ana {w} el youm", "men embare7 w ana {w}"]},
    "exam_stress": {"en": ["I'm {w} about the exam", "I feel {w} before my finals", "I'm {w} because of the midterm", "exams make me {w}"],
                    "ar": ["انا {w} من الامتحان", "حاسس اني {w} قبل الفاينل", "انا {w} بسبب الميدترم", "الامتحانات خلتني {w}"],
                    "fr": ["ana {w} men el emt7an", "7asess eny {w} abl el final", "el emt7anat 3amalatny {w}"]},
    "unmotivated": {"en": ["I'm so {w} to study", "I feel {w} today", "I'm {w} and can't start", "honestly I'm just {w}"],
                    "ar": ["انا {w} من المذاكرة", "حاسس اني {w} النهاردة", "انا {w} ومش عارف ابدا", "بصراحة انا {w}"],
                    "fr": ["ana {w} men el mozakra", "7asess eny {w} el youm", "ana {w} w mesh 3aref abda2"]},
    "positive": {"en": ["I'm so {w} today", "I feel {w}", "I'm {w} about my progress", "feeling {w} after studying"],
                 "ar": ["انا {w} النهاردة", "حاسس اني {w}", "انا {w} بتقدمي", "حاسس اني {w} بعد المذاكرة"],
                 "fr": ["ana {w} el youm", "7asess eny {w}", "ana {w} b ta2adomy"]},
}


def count_words():
    return sum(len(v) for langs in LEXICON.values() for v in langs.values())
