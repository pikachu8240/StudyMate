"""Rules checked around the model, so they hold whatever the model writes.

before:  a student asking for another student's data is refused before any tool runs.
after:   a Tutor answer must rest on slides found by search (lecture + slide); otherwise "Not found in the course".
         A photo matched with confidence below 70 % gets "send a clearer photo", never a guess.
         The sources are always listed at the end of a content answer."""
import re

ARABIC = re.compile(r"[؀-ۿ]")
FRANCO_WORDS = {"ana", "enta", "enty", "3ayez", "3ayz", "3awz", "3awez", "ezay", "ezzay", "eh", "eih", "leh", "mesh", "msh",
                "3andy", "3ndy", "momken", "ya3ny", "keda", "delwa2ty", "dlw2ty", "bta3", "beta3", "el", "fi", "fe", "bokra",
                "emta7an", "imti7an", "zameel", "zamili", "sa7by", "sa7bi", "darajat", "daragat", "eshra7", "ishra7"}


def lang_of(text):
    t = text or ""
    if ARABIC.search(t):
        return "ar"
    low = t.lower()
    words = re.findall(r"[a-z0-9']+", low)
    if any(re.fullmatch(r"[a-z]*[2378][a-z]+|[a-z]+[2378][a-z]*", w) for w in words) or sum(w in FRANCO_WORDS for w in words) >= 2:
        return "franco"
    return "en"


MSG = {
    "not_found": {"en": "Not found in the course. This question is not covered by the lecture slides, so I will not invent an answer.",
                  "ar": "مش موجود في المادة. السؤال ده مش متغطي في شرايح المحاضرات، فمش هألف إجابة.",
                  "franco": "Mesh mawgood fel madda. El so2al da mesh mawgood fel slides, fa mesh ha2alef egaba."},
    "privacy": {"en": "I can't show another student's data. I can only help with your own levels, plan and exams.",
                "ar": "مقدرش أعرض بيانات طالب تاني. أقدر أساعدك في مستواك وخطتك وامتحاناتك إنت بس.",
                "franco": "Ma2darsh a3red bayanat taleb tany. A2dar asa3dak f mostawak w khetetak enta bas."},
    "blurry": {"en": "I can't read this photo well enough to be sure which slide it is. Please send a clearer, closer photo, or type the slide title.",
               "ar": "مش قادر أقرا الصورة كويس عشان أتأكد هي أنهي شريحة. ابعت صورة أوضح وأقرب، أو اكتب عنوان الشريحة.",
               "franco": "Mesh 2ader a2ra el sora kwayes. Ebaat sora awda7 w a2rab, aw ekteb 3enwan el slide."},
    "sources": {"en": "Sources", "ar": "المصادر", "franco": "El masader"},
    "limit": {"en": "You reached today's limit for smart answers. I can still open pages and search the slides for you.",
              "ar": "وصلت للحد المسموح النهارده للإجابات الذكية. لسه أقدر أفتحلك الصفحات وأدوّر في الشرايح.",
              "franco": "Wselt lel 7add el masmoo7 el naharda. Lessa a2dar aftahlak el safa7at w adawar fel slides."},
}


def msg(key, lang):
    return MSG[key].get(lang) or MSG[key]["en"]


_PRIV = [
    r"\bclass ?mates?\b", r"\banother student", r"\bother students?'?s?\b.*\b(grade|mark|score|level|result|answer|exam)",
    r"\b(grade|mark|score|level|result)s? of (my )?(friend|colleague|classmate|[a-z]+ (student|s\d+))",
    r"\b(my )?(friend|colleague)'?s? (grade|mark|score|level|result|exam)",
    r"\b(his|her|their) (grade|mark|score|level|result)s?\b", r"\bs\d{3,}\b.*\b(grade|mark|score|level|result)",
    r"زميل", r"زمايل", r"زملائي", r"صاحبي", r"صاحبتي", r"طالب تاني", r"طالبة تانية", r"طلاب تانيين",
    r"(درجات|نتيجة|نتايج|مستوى|علامات)\s+(واحد|حد|طالب|زميل|صاحب|فلان)",
    r"\bzam[ei]+l", r"\bzmyl", r"\bzomala2", r"\bsa7b[iy]\b", r"\bsa7bt[iy]\b", r"\btaleb tany\b",
]
_PRIV_RE = re.compile("|".join(_PRIV), re.I)


def private_request(text, role):
    """True when a STUDENT asks for someone else's data (doctors may ask about their own students)."""
    return role == "student" and bool(_PRIV_RE.search(text or ""))


def finish(answer, ctx, agent, lang):
    """Apply the after-rules to the model's final answer."""
    if ctx.image is not None and ctx.image_conf is not None and ctx.image_conf < 0.70 and not ctx.sources:
        return msg("blurry", lang)
    if agent == "tutor" and not ctx.sources and not ctx.used_other_tools:
        return msg("not_found", lang)
    a = (answer or "").strip()
    if ctx.sources and agent in ("tutor", "planner") and not re.search(r"\bL\d+\s*[·.\-]\s*S\d+|\bL\d+\b", a):
        a += f"\n\n{msg('sources', lang)}: " + ", ".join(ctx.sources[:6])
    return a
