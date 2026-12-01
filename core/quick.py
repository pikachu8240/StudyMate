"""Rafiq layer 1 quick actions: things a student asks Rafiq TO DO that need no language model.
"I have an exam on 10/12, put it in the calendar" -> parse the date, save the exam date (countdown) and add a calendar event.
Pure parsing here; app.py does the saving (so it is easy to test)."""
import datetime as _d
import re

from core.care import norm

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
EXAM = r"(exam|midterm|mid-term|final|امتحان|ميد|اختبار|فاينل|فينال)"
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
    if not re.search(r"(\bhave\b|\bgot\b|\bis on\b|\bon\b|scheduled|\badd\b|record|\bput\b|\bsave\b|calendar|عند[يى]|يوم|سجل|ضيف|حط|تقويم|موعد)", t):
        return None
    day = parse_date(text, today)
    if not day:
        return None
    mixed = bool(re.search(r"(plan|خطه|مذاكر|ذاكر|study|help|ساعد|prepare|جهز|how|ازاي|what|ايه|quiz|كويز|summar|لخص|explain|اشرح|weak|ضعيف)", t)) and kind == "exam"
    return {"kind": kind, "date": day, "mixed": mixed}
