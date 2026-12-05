"""Rafiq layer 1 quick actions: things a student asks Rafiq TO DO that need no language model.
"I have an exam on 10/12, put it in the calendar" -> parse the date, save the exam date (countdown) and add a calendar event.
Pure parsing here; app.py does the saving (so it is easy to test)."""
import datetime as _d
import re

from core.care import norm

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
EXAM = r"(exam|midterm|mid-term|final|امتحان|ميد|اختبار|فاينل|فينال|emte7an|emt7an|imti7an|emtehan)"
QUIZ = r"(quiz|test|كويز|تيست)"
SEP = r"(?:/|-|\.|\s+شهر\s+|\s+month\s+|\s+of\s+)"


def parse_date(text, today=None):
    """A date written the Egyptian way (day first): 10/12, 10-12, "10 شهر 12", 2026-12-10, "after 5 days"/"بعد 5 ايام". None when there is none."""
    today = today or _d.date.today()
    t = norm(str(text or "").translate(_AR_DIGITS))
    m = re.search(r"\b(20\d\d)-(\d{1,2})-(\d{1,2})\b", t)
    if m:
        y, mo, d = int(m[1]), int(m[2]), int(m[3])
    else:
        m = re.search(r"(?<!\d)(\d{1,2})" + SEP + r"(\d{1,2})(?:" + SEP + r"(\d{2,4}))?(?!\d)", t)
        if m:
            d, mo = int(m[1]), int(m[2])
            y = int(m[3]) + (2000 if m[3] and len(m[3]) == 2 else 0) if m[3] else today.year
        else:
            m = re.search(r"(?:after|in|بعد)\s+(\d{1,3})\s*(?:days?|day|يوم|ايام|أيام)", t)
            if not m:
                return None
            return today + _d.timedelta(days=int(m[1]))
    try:
        day = _d.date(y, mo, d)
    except ValueError:
        return None
    if day < today and not (m and m.lastindex and m.lastindex >= 3 and m[3]):
        try:
            day = _d.date(y + 1, mo, d)
        except ValueError:
            return None
    return day


def detect(text, today=None):
    """-> {"kind": "exam" | "quiz", "date": date} when the message says there is an exam/quiz on a date; else None."""
    t = norm(text)
    kind = "exam" if re.search(EXAM, t) else ("quiz" if re.search(QUIZ, t) else None)
    if not kind:
        return None
    if re.search(r"(make|generate|اعمل|هات|ابعت|اديني|give me).{0,12}(quiz|test|كويز|تيست)", t) and not re.search(r"(exam|امتحان|midterm|ميد)", t):
        return None                                                    # "make me a quiz" is not an event
    if not re.search(r"(\bhave\b|\bgot\b|\bis on\b|\bon\b|scheduled|\badd\b|record|\bput\b|\bsave\b|calendar|عند[يى]|يوم|سجل|ضيف|حط|تقويم|موعد|3andy|3ndy|sagel|saggel|sagelo|dif\\b|7ot|calender)", t):
        return None
    day = parse_date(text, today)
    if not day:
        return None
    mixed = bool(re.search(r"(plan|خطه|مذاكر|ذاكر|study|help|ساعد|prepare|جهز|how|ازاي|what|ايه|quiz|كويز|summar|لخص|explain|اشرح|weak|ضعيف)", t)) and kind == "exam"
    return {"kind": kind, "date": day, "mixed": mixed}


# ------------------------------------------------------------------ small follow-ups layer 1 waits for ("what time is the exam?", "which course?")
import threading as _th
import time as _time

_PENDING, _PLOCK = {}, _th.Lock()
PENDING_TTL = 15 * 60


def pending_set(user, rec):
    with _PLOCK:
        if rec is None:
            _PENDING.pop(user, None)
        else:
            _PENDING[user] = {**rec, "at": _time.time()}


def pending_get(user):
    with _PLOCK:
        r = _PENDING.get(user)
        if r and _time.time() - r["at"] > PENDING_TTL:
            _PENDING.pop(user, None)
            return None
        return r


def parse_time(text):
    """"10", "10:30", "الساعة 10 الصبح", "2 الضهر", "9 بالليل", "at 3pm", "11 am" -> "HH:MM" or None."""
    t = norm(str(text or "").translate(_AR_DIGITS))
    m = re.search(r"(?:الساعه|الساعة|ساعه|at|el sa3a|sa3a)?\s*(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm|ص|م|الصبح|صباحا|الضهر|الظهر|العصر|المغرب|بالليل|مساء|مساءا|بليل)?", t)
    if not m or not re.search(r"\d", t):
        return None
    if not (m[2] or m[3] or re.search(r"الساعه|الساعة|ساعه|\bat\b|sa3a|o'?clock", t)):
        return None                                                   # a bare number is not a time unless the message is only that number
    h, mi = int(m[1]), int(m[2] or 0)
    ap = m[3] or ""
    if ap in ("pm", "م", "العصر", "المغرب", "بالليل", "مساء", "مساءا", "بليل") and h < 12:
        h += 12
    elif ap in ("الضهر", "الظهر") and h < 6:
        h += 12
    elif not ap and 1 <= h <= 7:                                      # "the exam is at 2" -> 14:00 (no exams at 2 am)
        h += 12
    if h > 23 or mi > 59:
        return None
    return f"{h:02d}:{mi:02d}"


REMIND = r"(remind|reminder|don'?t let me forget|فكرني|فكّرني|ذكرني|فكرنى|نبهني|نبهنى|تذكير|fakarny|fakkarny|zakarny)"
MSG_DOC = r"(message|tell|email|e-mail|write to|text).{0,25}(doctor|dr\b|professor|prof\b|lecturer|instructor)|(ابعت|ابعتلي|ابعتله|قول|قوله|بلغ|كلم|راسل|اكتب).{0,20}(للدكتور|لدكتور|الدكتور|للدكتوره|لدكتوره|دكتور)|(eb3at|2ool|kalem).{0,15}(doctor|dktor)"
MAKE_QUIZ = r"(make|create|generate|build|give me|prepare|set) .{0,20}(quiz|test|exam)|quiz me|test me|exam me|(اعمل|اعملي|اعمللي|اعملى|جهز|جهزلي|حضر|هات|حط)\s*(لي|لى)?\s*(كويز|امتحان|اختبار|تيست)|امتحني|امتحنى|اختبرني|اختبرنى|(e3melly|e3mely|e3mel|a3mel) (quiz|emt7an)|ekhtebarny|emte7anny"


def is_reminder(text):
    return bool(re.search(REMIND, norm(text)))


def is_message_doctor(text):
    return bool(re.search(MSG_DOC, norm(text)))


def is_make_quiz(text):
    return bool(re.search(MAKE_QUIZ, norm(text)))


def message_body(text):
    """The part of "ابعت للدكتور ... قوله اني تعبان النهاردة" / "tell the doctor that I'm sick" that should be sent."""
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    m = re.search(r"(?:قوله|قولها|قول له|قول لها|وقوله|وقول له|بلغه|وبلغه|ان |إن |إني |اني |انى |that |saying |say |tell (?:him|her|them) )(.+)$", t, re.I)
    body = (m[1] if m else t).strip(" :،,.-")
    return body if len(body) >= 3 else t


def count_in(text, default=10):
    """"10 questions", "١٥ سؤال", "عشرين سؤال" -> int."""
    t = norm(str(text or "").translate(_AR_DIGITS))
    m = re.search(r"(\d{1,2})\s*(?:questions?|q\b|سؤال|سوال|اسئله|اسيله|as2ela|so2al)", t)
    if m:
        return max(3, min(int(m[1]), 40))
    for w, n in (("عشرين", 20), ("خمستاشر", 15), ("عشره", 10), ("عشر", 10), ("twenty", 20), ("fifteen", 15), ("ten", 10), ("five", 5), ("خمس", 5)):
        if re.search(r"(?:^|\s)" + w + r"(?:\s|$)", t):
            return n
    return default
