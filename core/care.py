"""Rafiq's care module: what a student writes is first CLASSIFIED (no model needed, works in English / Arabic / Franco), then Rafiq acts.

  crisis   -> words about hurting oneself / ending one's life. Rafiq answers warmly with the hotline, and at once alerts the admin and the
              doctors of the student's courses (notification + a case in data/care_log.json). It never waits for a model or for approval.
  excuse   -> a clear reason (sick, hospital, family emergency ...) AND something missed (exam, lecture ...). Rafiq writes to the course
              doctor INSIDE the chat as the student's agent ("sent by Rafiq on behalf of ..."), notifies the doctor, and tells the student
              exactly what was sent. The doctor answers in the same conversation.
  ask      -> something is missing (what is wrong? which exam? which course?): Rafiq asks once and remembers for 20 minutes.
Everything is logged; nothing here guesses a diagnosis. data/care_log.json, data/care_pending.json, data/care_settings.json."""
import json
import re
import secrets
import threading
import time
from datetime import datetime

import config

_lock = threading.Lock()
LOG = lambda: config.BASE_DIR / "data" / "care_log.json"
PENDING = lambda: config.BASE_DIR / "data" / "care_pending.json"
SETTINGS = lambda: config.BASE_DIR / "data" / "care_settings.json"
PENDING_TTL = 20 * 60
MAX_EXCUSES_PER_HOUR = 3
DEFAULTS = {"hotline": "16328", "hotline_name_en": "General Secretariat of Mental Health hotline (Egypt)",
            "hotline_name_ar": "الخط الساخن للأمانة العامة للصحة النفسية", "emergency": "123", "extra": ""}


# ------------------------------------------------------------------ tiny json stores
def _load(f, default):
    try:
        return json.loads(f().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(f, data):
    p = f()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def settings():
    s = dict(DEFAULTS)
    s.update({k: v for k, v in _load(SETTINGS, {}).items() if k in DEFAULTS and isinstance(v, str)})
    return s


def set_settings(raw):
    s = {}
    for k in DEFAULTS:
        v = str((raw or {}).get(k, "")).strip()[:120]
        if k in ("hotline", "emergency"):
            v = re.sub(r"[^0-9+ ]", "", v)
        if v:
            s[k] = v
    _save(SETTINGS, s)
    return settings()


# ------------------------------------------------------------------ text normal form
_AR_TASHKEEL = re.compile(r"[ً-ٰٟـ]")


def norm(text):
    t = _AR_TASHKEEL.sub("", str(text or "").lower())
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()


def _any(patterns, t):
    return any(re.search(p, t) for p in patterns)


# ------------------------------------------------------------------ word lists (normalised; Arabic without diacritics)
CRISIS = [
    r"\bkill (my ?self|me)\b", r"[هح]قتل نفس", r"\b(mesh|msh|m4) (3ayez|3ayz|3awez|3aiz) a3[ie]+sh\b", r"\bsuicid", r"\bend (my|it all|my own) ?(life)?\b", r"\bwant to die\b", r"\bwanna die\b", r"\bdon'?t want to (live|be alive|exist)\b",
    r"\bhurt(ing)? my ?self\b", r"\bself[- ]?harm", r"\bcut(ting)? my ?self\b", r"\bno reason to live\b", r"\bbetter off dead\b", r"\bnot worth living\b",
    r"\btake my (own )?life\b", r"\b(better|happier) (off )?without me\b", r"\bworld (is|would be) (a )?better (off )?without me", r"\b(rather|prefer to) be dead\b", r"\bwish i (was|were) dead\b", r"جنازتي", r"\bmesh (3ayez|3ayz|3awez|3aiz) a3[ie]+sh\b", r"\bya (re|ra)te?y?n?y? (ma|met)", r"\bi (will|am going to|'m going to|wanna|want to) die\b",
    r"انتحر", r"اقتل نفسي", r"اقتل نفسى", r"ا?موت نفسي", r"عايز اموت", r"عاوز اموت", r"عايزه اموت", r"عاوزه اموت", r"نفسي اموت", r"هموت نفسي", r"هنهي حياتي", r"انهي حياتي",
    r"مش عايز اعيش", r"مش عاوز اعيش", r"مش عايزه اعيش", r"مش عاوزه اعيش", r"ماعدتش عايز اعيش", r"اذي نفسي", r"ايذاء نفسي", r"اجرح نفسي", r"اقطع ايدي",
    r"تعبت من الحياه", r"زهقت من الحياه", r"الموت احسن", r"ارتاح من الدنيا", r"مفيش فايده من حياتي", r"كرهت حياتي",
    r"3ayez a?moot", r"3ayz a?moot", r"3awez a?moot", r"mesh 3ayez a3eesh", r"mesh 3ayz a3ish", r"ha2tol nafsy", r"haktol nafsy", r"antahar", r"ha?ntahar",
    r"3ayez a2tol nafsy", r"a2tol nafsy",
    r"نتحر", r"انتحار", r"\b3a[yw]e?z a?mo+t\b", r"\b3a[yw]za a?mo+t\b", r"\bnefs[iy] a?mo+t\b", r"\bha?nta7a?r", r"\bant[ae]7a?r",   # "هنتحر / بنتحر / حنتحر", Franco "3ayez amot"
    r"\b(no|not any) (point|reason) (in|to) (living|live|stay|go on|stay alive)\b", r"\bwish (i|that i) (was|were) dead\b", r"\bwish i (never woke|could just disappear|could disappear)", r"\bend it all\b",
    r"\bi'?m done with life\b", r"\bdon'?t deserve to live\b", r"\btired of being alive\b", r"\bwant (it all )?to (be )?over for good\b", r"\bgoodbye (message|letter|note)s?\b", r"\bjump(ing)? (off|from)\b",
    r"\btook too many pills\b", r"\bnever wake up\b", r"\bwithout me\b.*\b(better|happier)\b", r"\b(better|happier) (off )?without me\b", r"\bdisappear (forever|and never)\b",
    r"يا ريتني مت", r"ياريتني مت", r"مفيش سبب (يخليني )?(اكمل|اعيش|ابقى)", r"مش عايز ابقى موجود", r"مش عايز اصحى", r"ما?صحيش تاني", r"ما?صحاش تاني", r"اختفي (من الدنيا|للابد)", r"اختفي ومرجعش",
    r"الموت (هو )?(الحل|احسن)", r"مستاهلش اعيش", r"ملوش لازمه حياتي", r"رسايل وداع", r"ارمي نفسي", r"انهي حياتي", r"انهي حيات", r"ارتاح بالموت", r"احسن من غيري", r"هيبقى احسن من غيري", r"لو مشيت",
    r"ي?ا ?ريتني (ما|مت|م)", r"يا ?ريتني ما (صحيت|اتولدت|كنت)", r"مفيش فايد\w* من حيات", r"(ب|ا)جرح نفسي", r"انهي (بيها )?حيات", r"ينهي حيات", r"(ب|ا)ذي نفسي", r"بفكر (في )?(الانتحار|انتحر)",
    r"ya reteny mot", r"ya reteny ma se7ety", r"ha2tol nafsy", r"armi nafsy", r"nafsy aretah bel mot", r"mesh 3ayez a7a bokra", r"mesh 3ayez ab2a mawgood", r"3ayez akhtefy",
]
CRISIS_IDIOM = [r"من الضحك", r"من الجوع", r"من النوم", r"من الحر", r"من البرد", r"من الخوف", r"laugh", r"lol", r"hungry", r"sleep", r"ههه"]

STRONG_REASON = [
    r"\b(sick|ill|unwell|flu|fever|cold|covid|infection|vomit|migraine|headache|stomach|food poisoning|diarrh)", r"\b(hospital|emergency|surgery|operation|injur|accident|ambulance|funeral|passed away|died|death in)",
    r"\bnot feeling well\b", r"\bsick leave\b",
    r"مريض", r"عيان", r"دور برد", r"برد", r"انفلونزا", r"سخونيه", r"حراره", r"صداع", r"مغص", r"تسمم", r"مستشفي", r"عمليه", r"حادث", r"وفاه", r"عزاء", r"جنازه", r"ظرف طارئ", r"طوارئ", r"اسعاف", r"اجازه مرضيه",
    r"\b(ana )?(3ayan|mareed)\b", r"\bdawr bard\b", r"\bbard\b", r"\bmostashfa\b",
]
VAGUE_REASON = [r"\b(tired(?! of)|exhausted|stressed|overwhelmed|anxious|can'?t|cannot|not ready|problem)\b", r"تعبان", r"تعبانه", r"مرهق", r"مضغوط", r"مش قادر", r"مش قادره", r"ظروف", r"مشكله", r"زهقان", r"\bta3ban\b"]
ABSENCE = [
    r"\b(exam|midterm|mid-term|quiz|test|final|lecture|class|section|lab|tutorial|attend|attendance|absent|absence|miss|missing)\b",
    r"امتحان", r"ميد", r"كويز", r"اختبار", r"محاضره", r"سكشن", r"معمل", r"غياب", r"اغيب", r"هتغيب", r"مش هاقدر اجي", r"مش هقدر اجي", r"مش هجي", r"مش هاجي", r"مش هحضر", r"مش هاحضر", r"مش هقدر احضر", r"مقدرش اجي", r"مقدرش احضر",
    r"\bemt7an\b", r"\bimt7an\b", r"\bmo7adra\b", r"\bmesh hagy\b", r"\bmesh ha7dar\b",
]
DISTRESS = [
    r"\b(depress(ed|ion)|anxiety|anxious|panic( attack)?s?|hopeless|worthless|lonely|alone|burn(t|ed)? ?out|breaking down|can'?t cope|can'?t take (it|this) any ?more|falling apart|crying|empty inside|feel(ing)? (so )?(down|sad|low|numb))\b",
    r"\bi hate (myself|my life)\b", r"\bnobody (cares|understands)\b", r"\bnot okay\b", r"\bmental(ly)? (health|exhausted|drained)\b",
    r"مكتيب", r"اكتياب", r"قلق", r"قلقان", r"متوتر جدا", r"نوبه? ?(هلع|قلق)", r"خنقه", r"مخنوق (اوي|جدا|خالص|قوي)", r"مخنوق.{0,20}مش قادر", r"حاسس بالوحده", r"وحيد", r"زهقت", r"محبط", r"يايس", r"احباط", r"مفيش امل",
    r"مش قادر اكمل", r"مش قادره اكمل", r"مش قادر استحمل", r"انهيار", r"منهار", r"منهاره", r"بعيط", r"مفيش حد فاهمني", r"نفسيتي (تعبانه|وحشه|زفت)", r"ضغط نفسي", r"تعبان نفسيا", r"تعبانه نفسيا",
    r"\b(ana )?(ta3ban nafseyan|nafseety ta3ba?na|mekta2eb|makhnoo?2|mohbat|7asess belwa7da|manhar)\b",
]
CANCEL = [r"^(no|nope|cancel|never ?mind|forget it|stop)\b", r"^(لا|الغي|الغاء|خلاص|مش مهم|سيبك|مفيش حاجه)\b", r"^la2?\b"]


_KILL_IDIOM = re.compile(r"\b(will|would|gonna|going to|is|are|'ll|might|could) (literally )?kill(ing)? me\b")


def _is_crisis(t):
    t = _KILL_IDIOM.sub(" ", t)                                       # "this exam will kill me" is a joke, "I want to kill myself" is not
    if not _any(CRISIS, t):
        return False
    return not (_any(CRISIS_IDIOM, t) and not _any([r"suicid", r"kill (my ?self|me)", r"انتحر", r"اقتل نفسي", r"hurt my ?self"], t))


def classify(text):
    """-> {"kind": "crisis" | "excuse" | "ask_reason" | "ask_absence" | None, "reason": bool, "absence": bool}.  Pure function, no model."""
    t = norm(text)
    if not t:
        return {"kind": None}
    if _is_crisis(t):
        return {"kind": "crisis"}
    strong, vague, absent = _any(STRONG_REASON, t), _any(VAGUE_REASON, t), _any(ABSENCE, t)
    words = len(t.split())
    if strong and absent:
        return {"kind": "excuse", "reason": True, "absence": True}
    if _any(DISTRESS, t) and not strong:
        return {"kind": "support", "absence": absent}                # emotional distress, not a crisis: warm reply + the support unit
    if (vague and absent) and not strong:
        return {"kind": "ask_reason", "absence": True}               # "I'm tired, can't come to the exam": what is wrong?
    if strong and not absent and words <= 14:
        return {"kind": "ask_absence", "reason": True}               # "I have a cold": do you want me to tell the doctor? what will you miss?
    if vague and not absent and words <= 8 and re.search(r"\b(i'?m|i am|ana)\b|تعبان|مرهق|مضغوط|زهقان|مش قادر", t):
        return {"kind": "ask_reason"}                                # "I'm tired": what is wrong?
    return {"kind": None}


# ------------------------------------------------------------------ texts
TXT = {
    "sorry_ask_reason": ("I'm sorry you're feeling that way. What's wrong exactly — are you unwell, or is it something else? If you can't make an exam or a lecture, tell me which one and I'll let your doctor know.",
                         "ألف سلامة عليك. إيه اللي حصل بالظبط؟ تعبان صحيًا ولا في حاجة تانية؟ ولو مش هتقدر تحضر امتحان أو محاضرة قولي أنهي واحدة وأنا أبلّغ الدكتور."),
    "ask_absence": ("Get well soon. Will this make you miss an exam or a lecture? Tell me which one (and the course) and I'll message your doctor for you.",
                    "ألف سلامة عليك. ده هيخليك تفوّت امتحان أو محاضرة؟ قولي أنهي واحدة (واسم المادة) وأنا أبعت للدكتور بدالك."),
    "ask_course": ("Which course is this for? {courses}", "ده لأنهي مادة؟ {courses}"),
    "sent": ("I've messaged {doctors} for you. Here is exactly what I sent:\n“{msg}”\nIf the doctor replies, you'll find it in Chat. Feel better soon!",
             "بعتّ لـ {doctors} بالنيابة عنك. ده نص اللي اتبعت بالظبط:\n«{msg}»\nلو الدكتور رد هتلاقيه في المحادثات. ألف سلامة عليك!"),
    "sent_notify_only": ("I notified {doctors} for you (they can't receive chat messages from you, so it went as a notification). What I sent:\n“{msg}”",
                         "نبّهت {doctors} بالنيابة عنك (مش بيقدر يستقبل رسايل منك فاتبعت إشعار). اللي اتبعت:\n«{msg}»"),
    "dup": ("I already told {doctors} about this today, no need to repeat it. If something changed, tell me.",
            "أنا بلّغت {doctors} بالموضوع ده النهارده فعلًا، مش لازم أكرره. لو في جديد قولي."),
    "limit": ("I've sent a few excuses in the last hour already. Please write to your doctor directly in Chat.", "بعتّ كذا عذر في آخر ساعة. ياريت تكلم الدكتور مباشرة من المحادثات."),
    "no_doctor": ("I couldn't find a doctor for your courses, so I told the admin instead.", "ملقيتش دكتور لمواديك فبلّغت الأدمن بدل كده."),
    "cancelled": ("OK, I won't send anything.", "تمام، مش هبعت حاجة."),
    "crisis": ("I'm really glad you told me, and I'm taking what you wrote seriously. You are not alone, and what you feel can get better with support.\n\n"
               "• Please talk to someone right now — a family member, a friend, or someone you trust.\n"
               "• {hotline_name}: {hotline}  ·  Emergency / ambulance: {emergency}\n{extra}"
               "• I have also let the admin and your doctors know, so that someone from the university can check on you and talk to you. That is only so you get support.\n\n"
               "If you are in danger right now, call {emergency} or go to the nearest hospital, and stay with someone. I'm here and listening — tell me what's going on.",
               "أنا مبسوط إنك قلتلي، وكلامك ده جاد بالنسبالي. إنت مش لوحدك، والإحساس ده ممكن يتحسن بالدعم.\n\n"
               "• من فضلك كلّم حد دلوقتي — حد من أهلك أو صاحب أو شخص بتثق فيه.\n"
               "• {hotline_name}: {hotline}  ·  الطوارئ / الإسعاف: {emergency}\n{extra}"
               "• وكمان بلّغت الأدمن والدكاترة علشان حد من الجامعة يطمّن عليك ويتكلم معاك. ده بس علشان تلاقي دعم.\n\n"
               "لو إنت في خطر دلوقتي اتصل بـ {emergency} أو روح أقرب مستشفى وخليك مع حد. أنا هنا وبسمعك — احكيلي إيه اللي بيحصل."),
    "support": ("I'm sorry you're going through this, and I'm glad you said it. Feeling this way is hard, and it is not a weakness — it can get lighter with support.\n\n"
                "• Talking to someone helps: a friend, someone in your family, or the university counselling unit.\n"
                "• {hotline_name}: {hotline}  ·  Emergency: {emergency}\n{extra}"
                "• If this is affecting your studies (an exam or a lecture you can't attend), tell me which one and I'll let your doctor know for you.\n\n"
                "I'm not a therapist, but I'm here — what is making it so heavy right now?",
                "ألف سلامة عليك، وأنا مبسوط إنك قلتلي. الإحساس ده تقيل وده مش ضعف — وممكن يخف بالدعم.\n\n"
                "• الكلام مع حد بيفرق: صاحب، حد من أهلك، أو وحدة الإرشاد والدعم النفسي في الجامعة.\n"
                "• {hotline_name}: {hotline}  ·  الطوارئ: {emergency}\n{extra}"
                "• لو ده بيأثر على مذاكرتك (امتحان أو محاضرة مش هتقدر تحضرها) قولي أنهي واحدة وأنا أبلّغ الدكتور بدالك.\n\n"
                "أنا مش معالج نفسي، بس أنا هنا — إيه اللي مخلّي الموضوع تقيل عليك دلوقتي؟"),
    "doc_title": ("{name} sent you an excuse (via Rafiq)", "{name} بعتلك عذر (عن طريق رفيق)"),
    "crisis_title": ("⚠ Urgent: {name} may need support", "⚠ عاجل: {name} ممكن يحتاج دعم"),
    "crisis_body": ("Rafiq detected a very sensitive message. Please contact the student as soon as you can. Message: “{msg}”",
                    "رفيق التقط رسالة حساسة جدًا. من فضلك تواصل مع الطالب في أقرب وقت. الرسالة: «{msg}»"),
}


def _support_vars():
    c = settings()
    extra = ("• " + c["extra"] + "\n") if c.get("extra") else ""
    return {"hotline": c["hotline"], "emergency": c["emergency"], "extra": extra, "hotline_name": c["hotline_name_en"], "hotline_name_ar": c["hotline_name_ar"]}


def s(key, lang="en", **kw):
    if key == "support" and lang == "ar":
        kw["hotline_name"] = kw.get("hotline_name_ar", kw.get("hotline_name", ""))
    en, ar = TXT[key]
    return (ar if lang == "ar" else en).format(**kw)


# ------------------------------------------------------------------ pending clarification
def _pending_get(key):
    p = _load(PENDING, {}).get(key)
    if p and time.time() - p.get("t", 0) < PENDING_TTL:
        return p
    return None


def _pending_set(key, data):
    with _lock:
        d = {k: v for k, v in _load(PENDING, {}).items() if time.time() - v.get("t", 0) < PENDING_TTL}
        if data is None:
            d.pop(key, None)
        else:
            d[key] = {**data, "t": time.time()}
        _save(PENDING, d)


# ------------------------------------------------------------------ case log
def cases():
    return _load(LOG, [])


def _log(entry):
    with _lock:
        rows = cases()
        entry = {"id": secrets.token_hex(4), "time": datetime.now().strftime("%Y-%m-%d %H:%M"), "status": "open", **entry}
        rows.append(entry)
        _save(LOG, rows[-1000:])
    return entry


def mark_handled(cid, by):
    with _lock:
        rows = cases()
        for r in rows:
            if r["id"] == cid and r["status"] == "open":
                r["status"], r["handled_by"], r["handled_at"] = "handled", by, datetime.now().strftime("%Y-%m-%d %H:%M")
                _save(LOG, rows)
                return True
    return False


def _sent_recently(code, seconds):
    cut = datetime.fromtimestamp(time.time() - seconds).strftime("%Y-%m-%d %H:%M")
    return [r for r in cases() if r.get("student") == code and r.get("kind") in ("excuse", "message") and r["time"] >= cut]


# ------------------------------------------------------------------ acting
def _doctors_for(courses, owner_of):
    """Distinct doctor user keys of these courses ('d:<id>')."""
    out = []
    for c in courses:
        o = owner_of(c)
        if o and "d:" + o not in out:
            out.append("d:" + o)
    return out


def handle(text, *, student, name, courses, course_names, owner_of, person_name, lang, push, link_for, chat_mod, master_key):
    """Run the care module for one student message. Returns None (not a care message) or {"answer", "kind", "case"}.
    All outside things (course owners, notifications, chat) come in as arguments, so the module is easy to test."""
    key = "s:" + student
    t = norm(text)
    pend = _pending_get(key)
    if pend and _any(CANCEL, t):
        _pending_set(key, None)
        return {"answer": s("cancelled", lang), "kind": "cancel", "case": None}
    if pend and classify(text)["kind"] != "crisis":
        merged = (pend["text"] + " . " + text)[:600]
        cl = classify(merged)
        picked = _match_course(t, courses, course_names)
        if cl["kind"] == "excuse":
            _pending_set(key, None)
            return _send_excuse(merged, picked or pend.get("course"), pend.get("asked_course", False), student=student, name=name, courses=courses, owner_of=owner_of,
                                person_name=person_name, lang=lang, push=push, link_for=link_for, chat_mod=chat_mod, master_key=master_key, course_names=course_names)
        if pend.get("need") == "course" and picked:
            _pending_set(key, None)
            return _send_excuse(pend["text"], picked, True, student=student, name=name, courses=courses, owner_of=owner_of, person_name=person_name, lang=lang,
                                push=push, link_for=link_for, chat_mod=chat_mod, master_key=master_key, course_names=course_names)
    cl = classify(text)
    kind = cl["kind"]
    if kind is None:
        return None
    if kind == "support":
        _pending_set(key, {"text": text[:300], "need": "absence"} if cl.get("absence") else None)
        return {"answer": s("support", lang, **_support_vars()), "kind": "support", "case": None}
    if kind == "crisis":
        _pending_set(key, None)
        return _crisis(text, student=student, name=name, courses=courses, owner_of=owner_of, lang=lang, push=push, master_key=master_key)
    if kind == "excuse":
        _pending_set(key, None)
        return _send_excuse(text, _match_course(t, courses, course_names), False, student=student, name=name, courses=courses, owner_of=owner_of, person_name=person_name,
                            lang=lang, push=push, link_for=link_for, chat_mod=chat_mod, master_key=master_key, course_names=course_names)
    _pending_set(key, {"text": text[:300], "need": kind})
    return {"answer": s("sorry_ask_reason" if kind == "ask_reason" else "ask_absence", lang), "kind": kind, "case": None}


def _match_course(t, courses, course_names):
    for c in courses:
        names = [c.lower()] + [norm(n) for n in (course_names(c) or []) if n]
        if any(n and n in t for n in names):
            return c
    return None


def _send_excuse(text, course, asked, *, student, name, courses, owner_of, person_name, lang, push, link_for, chat_mod, master_key, course_names):
    key = "s:" + student
    if len(_sent_recently(student, 3600)) >= MAX_EXCUSES_PER_HOUR:
        return {"answer": s("limit", lang), "kind": "excuse_limit", "case": None}
    cs = [course] if course else list(courses)
    docs = _doctors_for(cs, owner_of)
    if not course and len(docs) > 1 and not asked:                       # several doctors, no course named: ask once
        _pending_set(key, {"text": text[:300], "need": "course", "asked_course": True})
        listing = "، ".join(f"{c} ({(course_names(c) or [''])[0]})" for c in courses) if lang == "ar" else ", ".join(f"{c} ({(course_names(c) or [''])[0]})" for c in courses)
        return {"answer": s("ask_course", lang, courses=listing), "kind": "ask_course", "case": None}
    fallback = False
    if not docs:
        docs, fallback = [master_key], True
    said = re.sub(r"\s+", " ", text).strip()[:300]
    first = name.split()[0] if name else student
    body = (f"🤖 Rafiq — sent on behalf of {name} ({student})" + (f" · {', '.join(cs)}" if cs else "") + f"\n“{said}”\n"
            f"Rafiq understood this as an excuse (reason + a missed exam/lecture). You can reply here — {first} will be notified.")
    if lang == "ar":
        body = (f"🤖 رفيق — مبعوتة بالنيابة عن {name} ({student})" + (f" · {', '.join(cs)}" if cs else "") + f"\n«{said}»\n"
                f"رفيق فهمها كعذر (سبب + امتحان/محاضرة هيتغيب عنها). تقدر ترد هنا — {first} هيوصله إشعار.")
    dkey = {d: None for d in docs}
    day = datetime.now().strftime("%Y-%m-%d")
    dup = [r for r in cases() if r.get("student") == student and r.get("kind") == "excuse" and r["time"].startswith(day) and r.get("course") == (course or "")
           and (norm(said) in norm(r.get("text")) or norm(r.get("text")) in norm(said))]
    if dup:
        return {"answer": s("dup", lang, doctors=_names(docs, person_name)), "kind": "excuse_dup", "case": dup[-1]}
    delivered, notified = [], []
    for d in docs:
        link = link_for(d)
        push([d], "care", s("doc_title", lang, name=name), said[:140], link)
        notified.append(d)
        if chat_mod.send_system(key, d, body, via="rafiq")[1] == "":
            delivered.append(d)
    case = _log({"kind": "excuse", "student": student, "name": name, "course": course or "", "text": said, "to": notified, "chat": delivered, "fallback": fallback})
    names = _names(notified, person_name)
    ans = s("sent" if delivered else "sent_notify_only", lang, doctors=names, msg=body.split("\n", 1)[1].split("\n")[0].strip("“”«»") if False else said)
    if fallback:
        ans = s("no_doctor", lang) + "\n\n" + ans
    return {"answer": ans, "kind": "excuse", "case": case}


def _names(keys, person_name):
    return ", ".join(person_name(k) or k for k in keys) or "—"


def _crisis(text, *, student, name, courses, owner_of, lang, push, master_key):
    st = settings()
    recipients = [master_key] + [d for d in _doctors_for(courses, owner_of) if d != master_key]
    said = re.sub(r"\s+", " ", text).strip()[:200]
    case = _log({"kind": "crisis", "student": student, "name": name, "courses": list(courses), "text": said, "to": recipients})
    for to in recipients:                                              # one notification each, in the language of the site's default (both languages in the body)
        push([to], "care", s("crisis_title", "en", name=name) + " / " + s("crisis_title", "ar", name=name), s("crisis_body", lang, msg=said), "/care")
    extra = ("• " + st["extra"] + "\n") if st.get("extra") else ""
    ans = s("crisis", lang, hotline=st["hotline"], hotline_name=st["hotline_name_ar" if lang == "ar" else "hotline_name_en"], emergency=st["emergency"], extra=extra)
    return {"answer": ans, "kind": "crisis", "case": case}


# ------------------------------------------------------------------ a plain message to the course doctor ("send the embedded doctor: I'm sick today")
TXT.update({
    "msg_ask_course": ("Which course's doctor should I write to? {courses}", "أبعت لدكتور أنهي مادة؟ {courses}"),
    "msg_sent": ("Sent to {doctors} in Chat, on your behalf. Exactly what I sent:\n“{msg}”\nYou'll be notified when the doctor replies.",
                 "اتبعتت لـ {doctors} في المحادثات بالنيابة عنك. ده النص اللي اتبعت بالظبط:\n«{msg}»\nهيوصلك إشعار لما الدكتور يرد."),
    "msg_blocked": ("I couldn't deliver it in Chat, so I sent {doctors} a notification with your message:\n“{msg}”",
                    "مقدرتش أوصلها في المحادثات، فبعتّ لـ {doctors} إشعار فيه رسالتك:\n«{msg}»"),
    "msg_no_doctor": ("I couldn't find that doctor among your course doctors. Tell me the course or the doctor's name as it appears in Chat.", "ملقتش الدكتور ده ضمن دكاترة موادك. قولي اسم المادة أو اسم الدكتور زي ما ظاهر في الشات."),
    "msg_empty": ("What should I tell the doctor? Write the message and I'll send it.", "أقول للدكتور إيه؟ اكتب الرسالة وأنا أبعتها."),
})


def send_message(text, course, *, student, name, courses, course_names, owner_of, person_name, lang, push, link_for, chat_mod, master_key, only_doctor=None):
    """Rafiq writes the student's message to the doctor of `course` (or to `only_doctor`, a key 'd:<id>' that must be one of the student's own doctors) in Chat (as the student's agent) and logs it on the Care page.
    -> {"answer", "kind": "message" | "ask_course" | "excuse_limit" | "msg_empty", "case"}"""
    said = re.sub(r"\s+", " ", str(text or "")).strip()[:400]
    if len(said) < 2:
        return {"answer": s("msg_empty", lang), "kind": "msg_empty", "case": None}
    if len(_sent_recently(student, 3600)) >= MAX_EXCUSES_PER_HOUR:
        return {"answer": s("limit", lang), "kind": "excuse_limit", "case": None}
    docs = _doctors_for([course] if course else list(courses), owner_of)
    if only_doctor:
        docs = [only_doctor] if only_doctor in _doctors_for(list(courses), owner_of) else []
        if not docs:
            return {"answer": s("msg_no_doctor", lang), "kind": "no_doctor", "case": None}
    if not course and not only_doctor and len(docs) > 1:
        listing = ", ".join(f"{c} ({(course_names(c) or [''])[0]})" for c in courses)
        return {"answer": s("msg_ask_course", lang, courses=listing), "kind": "ask_course", "case": None}
    if not docs:
        docs = [master_key]
    key = "s:" + student
    body = (f"🤖 Rafiq — message from {name} ({student})" + (f" · {course}" if course else "") + f"\n“{said}”" if lang != "ar" else
            f"🤖 رفيق — رسالة من {name} ({student})" + (f" · {course}" if course else "") + f"\n«{said}»")
    delivered = []
    for d in docs:
        push([d], "care", (f"Message from {name}" if lang != "ar" else f"رسالة من {name}"), said[:140], link_for(d))
        if chat_mod.send_system(key, d, body, via="rafiq")[1] == "":
            delivered.append(d)
    case = _log({"kind": "message", "student": student, "name": name, "course": course or "", "text": said, "to": docs, "chat": delivered, "fallback": False})
    return {"answer": s("msg_sent" if delivered else "msg_blocked", lang, doctors=_names(docs, person_name), msg=said), "kind": "message", "case": case}
