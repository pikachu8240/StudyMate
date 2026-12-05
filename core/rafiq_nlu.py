"""Rafiq layer-1 understanding model: one trained classifier that reads what a student wrote (English / Arabic, and Franco read as Arabic)
and says what he wants - or how he feels - WITHOUT any LLM or API key.  It is the "always-on" layer; when the LLM agent (layer 2) is on, its
prediction is handed to the agent as a hint, so the two layers work as one.

  data     REAL public datasets (scripts/build_real_corpus.py: Kaggle "Sentiment Analysis for Mental Health", GoEmotions, EmoTone-AR, ASTD,
           CairoDep, Egyptian mental-disorder texts, Arabic suicide/depression tweets, Amazon MASSIVE, the team's Egyptian student CSV)
           + team-written phrases for the app's own commands and Franco (core/nlu_seeds*.py) + phrases the admin adds (data/care_model/custom.json)
  model    TF-IDF (word 1-2 grams + character 2-5 grams, Franco transliterated to Arabic) -> Logistic Regression / calibrated linear SVM,
           chosen on a validation split; the test split is scored once
  honest   train / validation / test are disjoint (team phrases split by core message, so no variant of a test message is seen in training)
  files    models/care/care_nlu.joblib, data/care_model/dataset.csv (every message, its label, split and the model's prediction),
           data/care_model/custom.json, data/care_model/replies.json, static/reports/care_nlu/metrics.json + confusion_matrix.png + learning_curve.png
"""
import csv
import json
import random
import re
import threading
from datetime import datetime

import config
from core import nlu_seeds, nlu_seeds2, nlu_lexicon, franco
from core.care import norm

_lock = threading.Lock()
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
DIR = lambda: config.BASE_DIR / "data" / "care_model"
RT = lambda: DIR() / "runtime"                                                  # what the admin's "Retrain" writes (git-ignored, so `git pull` never conflicts)
SHIP_MODEL = lambda: config.BASE_DIR / "models" / "care" / "care_nlu.joblib"      # the model shipped in the repo (built by scripts/train_care_nlu.py / the notebook)
SHIP_REPORT = lambda: config.BASE_DIR / "static" / "reports" / "care_nlu"
SHIP_DATA = lambda: config.BASE_DIR / "data" / "care_model" / "dataset.csv"
REAL = lambda: config.BASE_DIR / "data" / "care_model" / "raw" / "real_corpus.csv"   # built by scripts/build_real_corpus.py (git-ignored; dataset.csv keeps every real row)
MODEL = lambda: RT() / "care_nlu.joblib" if (RT() / "care_nlu.joblib").exists() else SHIP_MODEL()
REPORT = lambda: RT() if (RT() / "metrics.json").exists() else SHIP_REPORT()
DATASET = lambda: RT() / "dataset.csv" if (RT() / "dataset.csv").exists() else SHIP_DATA()
CLASSES = nlu_seeds.CLASSES
LANG_NAME = {"en": "English", "ar": "Arabic", "fr": "Franco"}
LABEL_AR = {"crisis": "خطر / أفكار انتحار", "distress": "ضيق نفسي (اكتئاب / قلق)", "negative": "زعلان / مخنوق", "sick_tired": "تعبان جسديًا",
            "exam_stress": "ضغط دراسة / امتحانات", "unmotivated": "مفيش حافز", "positive": "مبسوط", "plan_request": "طلب خطة مذاكرة",
            "quiz_request": "طلب كويز / امتحان", "progress_request": "سؤال عن المستوى", "exam_date": "ميعاد امتحان", "reminder": "تذكير / تقويم",
            "message_doctor": "رسالة للدكتور", "study_question": "سؤال في المادة", "smalltalk": "عادي / كلام عام", "off_topic": "طلب خارج الموقع"}
# how sure the model must be before layer 1 acts on its own (the safety classes act earlier on purpose)
THRESH = {"crisis": 0.6, "distress": 0.45, "negative": 0.5, "sick_tired": 0.5, "exam_stress": 0.5, "unmotivated": 0.5, "positive": 0.55, "plan_request": 0.55,
          "quiz_request": 0.55, "reminder": 0.55, "message_doctor": 0.55, "off_topic": 0.7}
_cache = {"model": None, "mtime": None}
JOB = {"running": False, "started": None, "done": None, "error": None, "result": None}     # the admin's background retrain


def prep(text):
    """What the model reads: normalised text; "اناتعبان" -> "انا تعبان"; a Franco message also gets its Arabic spelling."""
    t = str(text or "")
    if franco.is_franco(t):
        t = t + " " + franco.to_arabic(t)
    t = norm(t)
    t = re.sub(r"(?<![\u0600-\u06FF])(انا|اني)(?=[\u0600-\u06FF]{4,})(?!نيه|نيت)", r"\1 ", t)                         # glued words: "اناتعبان" -> "انا تعبان"
    t = re.sub(r"(?<![\u0600-\u06FF])مش(?=(عارف|قادر|عايز|عاوز|فاهم|هقدر|كويس|طايق))", "مش ", t)                     # "مشعارف" -> "مش عارف" (not "مشروع")
    return t


# ------------------------------------------------------------------ small json stores (admin-editable)
def _load(name, default):
    try:
        return json.loads((DIR() / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(name, data):
    DIR().mkdir(parents=True, exist_ok=True)
    (DIR() / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def custom():
    """Phrases the admin added: {"class": [{"text":..., "lang":..., "ar_spelling"?: ...}]}."""
    c = _load("custom.json", {})
    return {k: [x for x in v if isinstance(x, dict) and x.get("text")] for k, v in c.items() if k in CLASSES and isinstance(v, list)}


def _key(text):
    """How two phrases are compared: normalised, without spaces / punctuation (so "انا تعبان" == "اناتعبان" == "أنا تعبان")."""
    return re.sub(r"[\W_]+", "", norm(text))


def add_custom(cls, text, lang="ar"):
    """The admin picks Arabic or English. A phrase typed in Franco is understood as Arabic and keeps its Arabic spelling."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()[:200]
    if cls not in CLASSES or len(_key(text)) < 2:
        return False
    rec = {"text": text, "lang": lang if lang in ("ar", "en") else "ar", "added": datetime.now().strftime("%Y-%m-%d %H:%M")}
    if franco.is_franco(text):
        rec.update(lang="ar", franco=True, ar_spelling=franco.to_arabic(text))
    with _lock:
        c = _load("custom.json", {})
        if any(_key(x.get("text", "")) == _key(text) for v in c.values() if isinstance(v, list) for x in v if isinstance(x, dict)):
            return False                                            # already there (in any class)
        c.setdefault(cls, []).append(rec)
        _save("custom.json", c)
    return True


def remove_custom(cls, text):
    with _lock:
        c = _load("custom.json", {})
        before = len(c.get(cls, []))
        c[cls] = [x for x in c.get(cls, []) if x.get("text") != text]
        _save("custom.json", c)
    return len(c[cls]) < before


def replies():
    """Admin-edited reply texts: {"class": {"en": ..., "ar": ...}}. Several replies are separated by a line with --- (one is picked each time)."""
    r = _load("replies.json", {})
    return {k: v for k, v in r.items() if isinstance(v, dict)}


def set_reply(cls, en, ar):
    if cls not in REPLY_CLASSES:
        return False
    with _lock:
        r = replies()
        if en.strip() or ar.strip():
            r[cls] = {"en": en.strip()[:3000], "ar": ar.strip()[:3000]}
        else:
            r.pop(cls, None)
        _save("replies.json", r)
    return True


# ------------------------------------------------------------------ built-in replies for the classes layer 1 answers by itself (several each; one is picked)
REPLY = {
    "exam_stress": (["Exam pressure is real, and feeling it means you care. Let's make it smaller: pick the weakest topic, study it for 25 minutes, then rest 5.\n"
                     "• Tell me the course and how many days you have and I'll build you a plan right now.\n• Short, steady sessions beat one panic night.",
                     "Breathe — you have more time than it feels like. Exams feel huge when everything is in one pile.\n• Tell me the course and the exam date and I'll split it into small daily pieces.\n"
                     "• Want a 10-question quiz first so we see what you already know?",
                     "Stress before an exam is normal, it means your brain is getting ready. Two things that help right now:\n1. Write the 3 topics that worry you most.\n"
                     "2. Do one practice question on the first one.\nI can make the quiz and the plan for you — just name the course."],
                    ["ضغط الامتحانات حقيقي، وإنك حاسس بيه معناه إنك مهتم. خلينا نصغّره: اختار أضعف موضوع، ذاكره 25 دقيقة وارتاح 5.\n"
                     "• قولي اسم المادة وفاضل كام يوم وأنا أعملك خطة دلوقتي.\n• جلسات قصيرة ومنتظمة أحسن من ليلة ذعر.",
                     "خد نفس — الوقت اللي معاك أكتر مما انت حاسس. الامتحان بيبان كبير لما كل حاجة تبقى كوم واحد.\n• قولي المادة وميعاد الامتحان وأنا أقسمهالك حتت صغيرة كل يوم.\n"
                     "• تحب أعملك كويز 10 أسئلة الأول نشوف انت عارف إيه؟",
                     "التوتر قبل الامتحان طبيعي، ده معناه إن دماغك بتجهز. حاجتين يفرقوا دلوقتي:\n1. اكتب أكتر 3 مواضيع قلقانك.\n2. حل سؤال واحد على أولهم.\n"
                     "وأنا أعملك الكويز والخطة — قولي بس اسم المادة."]),
    "unmotivated": (["It happens to everyone — the hardest part is starting. Try the 5-minute rule: open one lecture and read only the first slide.\n"
                     "• Want me to build a small plan so you know exactly what to do first? Tell me the course and the days you have.",
                     "No motivation is normal; action usually comes before motivation, not after. Pick the easiest lecture and do 10 minutes only.\n"
                     "• I can turn it into a tiny plan or a 5-question quiz — which one?",
                     "Let's lower the bar: today the goal is just to open the material and read one page. Small wins build momentum.\n• Tell me the course and I'll pick the first step for you."],
                    ["ده بيحصل مع الكل — أصعب حاجة هي البداية. جرّب قاعدة الخمس دقايق: افتح محاضرة واحدة واقرا أول سلايد بس.\n"
                     "• تحب أعملك خطة صغيرة عشان تعرف تبدأ بإيه؟ قولي اسم المادة وعدد الأيام.",
                     "قلة الحماس طبيعية، والبداية بتيجي قبل الحماس مش بعده. اختار أسهل محاضرة وذاكر 10 دقايق بس.\n• أقدر أعملها لك خطة صغيرة أو كويز 5 أسئلة — تحب أنهي؟",
                     "خلينا نوطّي الهدف: النهاردة المطلوب بس تفتح المادة وتقرا صفحة واحدة. الإنجازات الصغيرة بتجر بعضها.\n• قولي اسم المادة وأنا أختارلك أول خطوة."]),
    "positive": (["That's wonderful to hear — well done! Keep that momentum going. Want a quick quiz to lock it in, or a plan for the next topic?",
                  "Love that! Moments like this are worth remembering on the hard days. Shall we use the energy for a short quiz?",
                  "Great news — proud of you! Tell me what's next and I'll help you plan it."],
                 ["ده خبر جميل — برافو عليك! كمّل بنفس الحماس. تحب كويز سريع يثبّت المعلومة، ولا خطة للموضوع الجاي؟",
                  "الله ينور! اللحظات دي افتكرها في الأيام الصعبة. نستغل الطاقة دي في كويز صغير؟",
                  "خبر حلو — فخور بيك! قولي الخطوة الجاية إيه وأنا أساعدك تخطط لها."]),
    "negative": (["I'm sorry today feels heavy. Do you want to tell me what happened? Sometimes saying it is half the relief.\n"
                  "• If it's about studying, I can make it lighter with a small plan.\n• If it's more than a bad day, the support unit is there for you: {hotline}.",
                  "That sounds like a rough day. It's okay to take a short break — a walk, water, 10 minutes away from the screen.\n"
                  "• When you're ready, tell me what's bothering you, or let's do one small study step together.",
                  "I hear you. Bad days happen and they pass. Is it the studies, or something else?\n• I'm here to listen, and if you want to talk to a person: {hotline}."],
                 ["سلامتك، حاسس إن النهاردة تقيل عليك. تحب تحكيلي إيه اللي حصل؟ ساعات الكلام لوحده بيريّح.\n"
                  "• لو الموضوع مذاكرة، أقدر أخففها عليك بخطة صغيرة.\n• ولو أكتر من يوم وحش، وحدة الدعم موجودة علشانك: {hotline}.",
                  "شكله يوم صعب. عادي تاخد بريك صغير — تتمشى، تشرب مية، 10 دقايق بعيد عن الشاشة.\n• لما تبقى جاهز قولي إيه مضايقك، أو نعمل خطوة مذاكرة صغيرة سوا.",
                  "سامعك. الأيام الوحشة بتيجي وبتعدي. الموضوع في المذاكرة ولا حاجة تانية؟\n• أنا هنا أسمعك، ولو حابب تكلم حد متخصص: {hotline}."]),
    "sick_tired": (["Get well soon. What's wrong exactly — are you unwell, or just worn out? If it makes you miss an exam or a lecture, tell me which one and I'll let your doctor know.",
                    "Sorry you're not feeling well. Rest first — your health comes before any lecture. Shall I tell your doctor, or move today's plan to tomorrow?"],
                   ["ألف سلامة عليك. إيه اللي حصل بالظبط؟ تعبان صحيًا ولا مرهق؟ ولو هيفوّتك امتحان أو محاضرة قولي أنهي واحدة وأنا أبلّغ الدكتور.",
                    "سلامتك. ارتاح الأول — صحتك أهم من أي محاضرة. تحب أبلّغ الدكتور، ولا أنقل خطة النهاردة لبكرة؟"]),
    "off_topic": (["That's outside what I can do here — I'm Masar's study assistant. I can help with your courses, plans, quizzes, exams and reminders."],
                  ["دي حاجة برة اللي أقدر أعمله هنا — أنا مساعد المذاكرة في مسار. أقدر أساعدك في المواد والخطط والكويزات والامتحانات والتذكير."]),
    "plan_made": ("Done — I built a {n}-day plan for {course}{cal}:\n{days}\nStart with the first day today; I'll adjust it if you tell me what changed.",
                  "تمام — عملتلك خطة {n} أيام لمادة {course}{cal}:\n{days}\nابدأ بأول يوم النهاردة، ولو حصل تغيير قولي وأنا أعدّلها."),
    "plan_ask_course": ("Sure — which course is it for? {courses}", "تمام — لأنهي مادة؟ {courses}"),
}
REPLY_CLASSES = ("exam_stress", "unmotivated", "positive", "negative", "sick_tired", "off_topic")


def variants(cls, lang):
    """All replies for a class in one language (the admin's own if set, else the built-in ones)."""
    r = replies().get(cls)
    if r and (r.get(lang) or "").strip():
        return [x.strip() for x in re.split(r"\n\s*-{3,}\s*\n", r[lang]) if x.strip()]
    en, ar = REPLY[cls]
    v = ar if lang == "ar" else en
    return list(v) if isinstance(v, list) else [v]


def reply_text(cls, lang, **kw):
    """One reply (picked at random among the variants), with {hotline} filled in."""
    t = random.choice(variants(cls, lang))
    if "{hotline}" in t:
        try:
            from core import care as _c
            st = _c.settings()
            kw.setdefault("hotline", f"{st['hotline_name_ar' if lang == 'ar' else 'hotline_name_en']} {st['hotline']}")
        except Exception:                                            # noqa: BLE001
            kw.setdefault("hotline", "16328")
    try:
        return t.format(**kw) if kw else t
    except (KeyError, IndexError, ValueError):
        return t


def defaults_text(cls, lang):
    en, ar = REPLY[cls]
    v = ar if lang == "ar" else en
    return "\n---\n".join(v) if isinstance(v, list) else v


# ------------------------------------------------------------------ dataset
def _typo(rng, s):
    if len(s) < 6:
        return s
    i = rng.randrange(1, len(s) - 2)
    kind = rng.choice(("drop", "swap", "dup"))
    if kind == "drop":
        return s[:i] + s[i + 1:]
    if kind == "swap":
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    return s[:i] + s[i] + s[i:]


def _fill(rng, tpl, lang):
    out = tpl
    if "{n}" in out:
        out = out.replace("{n}", str(rng.choice([2, 3, 4, 5, 7, 10, 14])))
    if "{c}" in out:
        out = out.replace("{c}", rng.choice(nlu_seeds.COURSES[lang]))
    return out


FIELDS = ["text", "label", "label_ar", "lang", "source", "dataset", "orig_label", "aug", "group", "split", "predicted", "predicted_ar", "correct", "words", "chars"]


def team_rows(seed=7, per_core=8, with_custom=True, gid0=10_000_000):
    """Team-written phrases (app commands + Franco) grown into variants, the feeling-word lexicon, and the admin's phrases.
    Every core message / word is one group, so all its variants land on the same side of the split."""
    rng = random.Random(seed)
    rows, gid = [], gid0
    cores = []
    for cls, langs in nlu_seeds.SEEDS.items():
        for lang, items in langs.items():
            for t in items:
                cores.append((cls, lang, t, "team"))
    admin = []
    if with_custom:
        for cls, items in custom().items():
            for x in items:
                admin.append((cls, x.get("lang", "ar"), x["text"], "admin"))
                if x.get("ar_spelling"):
                    admin.append((cls, "ar", x["ar_spelling"], "admin"))
    for cls, lang, tpl, src in cores:
        gid += 1
        seen = set()
        for k in range(per_core if src == "team" else 3):
            t = _fill(rng, tpl, lang)
            if k:
                t = rng.choice(nlu_seeds.OPENERS[lang]) + t + rng.choice(nlu_seeds.CLOSERS[lang])
                if rng.random() < 0.25:
                    t = _typo(rng, t)
                if lang != "ar" and rng.random() < 0.2:
                    t = t.lower()
            t = re.sub(r"\s+", " ", t).strip()
            if t and t not in seen:
                seen.add(t)
                rows.append({"text": t, "label": cls, "lang": lang, "group": gid, "source": src, "dataset": "masar_team" if src == "team" else "admin_phrases", "orig_label": cls})
    for cls, langs in nlu_lexicon.LEXICON.items():                      # every feeling WORD is its own group: the report measures unseen words
        for lang, words in langs.items():
            frames = nlu_lexicon.FRAMES[cls][lang]
            for w in words:
                gid += 1
                for fr in rng.sample(frames, min(3, len(frames))):
                    t = re.sub(r"\s+", " ", fr.replace("{w}", w)).strip()
                    rows.append({"text": t, "label": cls, "lang": lang, "group": gid, "source": "team", "dataset": "masar_lexicon", "orig_label": cls})
    for cls, lang, tpl, src in admin:                                   # last, so adding a phrase never moves the team / lexicon groups between splits
        gid += 1
        rows.append({"text": tpl, "label": cls, "lang": lang, "group": gid, "source": src, "dataset": "admin_phrases", "orig_label": cls})
        low = tpl.lower() if lang != "ar" else tpl
        if low != tpl:
            rows.append({"text": low, "label": cls, "lang": lang, "group": gid, "source": src, "dataset": "admin_phrases", "orig_label": cls})
    return rows


AUG_TARGET = 82000


def _elongate(rng, t):
    letters = [m.start() for m in re.finditer(r"[اويaeoiu]", t)]
    if not letters:
        return t
    i = rng.choice(letters)
    return t[:i] + t[i] * rng.choice((2, 3)) + t[i:]


def _augment(rows, target, seed=5):
    """Spelling variants of REAL short messages (a typo, a stretched letter, the first two Arabic words glued: "انا تعبان" -> "اناتعبان").
    Each variant keeps the group of the message it came from, so it is only ever used on the training side; the report counts them separately."""
    rng = random.Random(seed)
    pool = [r for r in rows if len(r["text"]) <= 140 and r["label"] not in ("smalltalk", "off_topic")]
    rng.shuffle(pool)
    out, seen = [], set()
    i = 0
    while len(out) < target and pool and i < 3 * len(pool):
        r = pool[i % len(pool)]
        i += 1
        t = r["text"]
        k = rng.random()
        if r["lang"] == "ar" and k < 0.30 and t.count(" ") >= 2:
            a, b = t.split(" ", 1)
            t = a + b
        elif k < 0.55:
            t = _typo(rng, t)
        elif k < 0.75:
            t = _elongate(rng, t)
        else:
            t = _typo(rng, _elongate(rng, t))
        if t == r["text"] or (t, r["label"]) in seen:
            continue
        seen.add((t, r["label"]))
        out.append({**r, "text": t, "aug": 1})
    return out


def real_rows(augment=True):
    """The real-dataset messages: from data/care_model/raw/real_corpus.csv when it was built here (plus spelling variants), else the rows kept in dataset.csv."""
    out = []
    path, from_ship = (REAL(), False) if REAL().exists() else (SHIP_DATA(), True)
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            for i, r in enumerate(csv.DictReader(f)):
                if r.get("source") != "real" or r.get("label") not in CLASSES:
                    continue
                out.append({"text": r["text"], "label": r["label"], "lang": r.get("lang") or "en", "group": i + 1, "source": "real", "aug": int(r.get("aug") or 0),
                            "dataset": r.get("dataset", ""), "orig_label": r.get("orig_label", ""), "split": r.get("split", "") if from_ship else ""})
    except OSError:
        pass
    if augment and not from_ship:
        out += _augment(out, AUG_TARGET)
    return out


def build_dataset(seed=7, per_core=8, with_custom=True):
    """-> list of {"text","label","lang","group","source","dataset","orig_label"}: real datasets + team phrases + admin phrases."""
    return real_rows() + team_rows(seed, per_core, with_custom)


def split_rows(rows, seed=11, val=0.12, test=0.18):
    """train / val / test by GROUP and class (a team core message and all its variants stay together; a real message is its own group).
    Real rows that already carry a split (from the shipped dataset.csv) keep it, so a retrain on the server is scored on the same test set."""
    rng = random.Random(seed)
    by = {}
    for r in rows:
        if r.get("split") in ("train", "val", "test"):
            continue
        by.setdefault((r["label"], r["source"] == "real"), set()).add(r["group"])
    where = {}
    for _, g in sorted(by.items(), key=lambda kv: str(kv[0])):
        g = sorted(g)
        rng.shuffle(g)
        n_te, n_va = max(1, int(round(len(g) * test))), max(1, int(round(len(g) * val)))
        for x in g[:n_te]:
            where[x] = "test"
        for x in g[n_te:n_te + n_va]:
            where[x] = "val"
    keep = []
    for r in rows:
        if r.get("aug") and r.get("split") not in ("train", "val", "test") and where.get(r["group"]) in ("val", "test"):
            continue                                                 # a spelling variant never lands in validation / test: those score only original messages
        keep.append(r)
    rows[:] = keep
    for r in rows:
        if r.get("source") == "admin":
            r["split"] = "train"                                     # what the admin adds is always learned
        elif r.get("split") not in ("train", "val", "test"):
            r["split"] = where.get(r["group"], "train")
    return rows


def write_dataset(rows, path=None):
    p = path or (RT() / "dataset.csv")
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:          # utf-8 with BOM: Excel shows the Arabic correctly
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "label_ar": LABEL_AR.get(r["label"], ""), "predicted_ar": LABEL_AR.get(r.get("predicted", ""), ""),
                        "words": len(str(r["text"]).split()), "chars": len(str(r["text"]))})
    return p


# ------------------------------------------------------------------ training
def _features(max_word=120_000, max_char=200_000):
    from sklearn.pipeline import FeatureUnion
    from sklearn.feature_extraction.text import TfidfVectorizer
    return FeatureUnion([("w", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), preprocessor=prep, sublinear_tf=True, min_df=2, max_features=max_word, dtype=__import__("numpy").float32)),
                         ("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), preprocessor=prep, sublinear_tf=True, min_df=2, max_features=max_char, dtype=__import__("numpy").float32))])


def _candidates():
    from sklearn.pipeline import Pipeline
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import LinearSVC
    from sklearn.calibration import CalibratedClassifierCV
    lr = lambda c: (lambda: Pipeline([("f", _features()), ("m", LogisticRegression(C=c, max_iter=3000, class_weight="balanced"))]))
    return {"logreg_C1": lr(1.0), "logreg_C3": lr(3.0)}                              # smaller C = stronger regularisation (less memorising); C=8 and a calibrated SVM were tried on 63k-96k messages and never won


def _weights(rows):
    """Team phrases are few but they are exactly the app's commands: give each a little more weight so 50,000 real tweets do not drown them."""
    return [2.0 if r["source"] == "admin" else 1.5 if r["source"] == "team" else 3.0 if r.get("dataset") == "egyptian_student_mh" else 0.6 if r.get("aug") else 0.7 if r.get("dataset") == "suicide_detection" else 1.0 for r in rows]


def _fit(name, rows):
    pipe = _candidates()[name]()
    X, y, w = [r["text"] for r in rows], [r["label"] for r in rows], _weights(rows)
    try:
        pipe.fit(X, y, m__sample_weight=w)
    except TypeError:
        pipe.fit(X, y)
    return pipe


def _scores_dict(classes, pr):
    return {classes[j]: float(pr[j]) for j in range(len(classes))}


def evaluate(pipe, te, log=print):
    """Accuracy, per-class / language / dataset numbers, confusion matrix and the safety numbers of a fitted model on rows `te`."""
    import numpy as np
    from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
    X, y = [r["text"] for r in te], [r["label"] for r in te]
    proba = pipe.predict_proba(X)
    labels = list(pipe.classes_)
    pred = [labels[i] for i in proba.argmax(1)]
    rep = classification_report(y, pred, labels=labels, output_dict=True, zero_division=0)
    acc_of = lambda idx: round(float(np.mean([pred[i] == y[i] for i in idx])), 4) if idx else None
    by_lang = {LANG_NAME[l]: acc_of([i for i, r in enumerate(te) if r["lang"] == l]) for l in LANG_NAME}
    by_ds = {}
    for i, r in enumerate(te):
        by_ds.setdefault(r.get("dataset") or r["source"], []).append(i)
    sc = lambda i: _scores_dict(labels, proba[i])
    lvl = [care_level(te[i]["text"], sc(i)) for i in range(len(te))]
    crisis_idx = [i for i, t in enumerate(y) if t == "crisis"]
    neutral = [i for i, t in enumerate(y) if t in ("smalltalk", "study_question", "quiz_request", "progress_request", "plan_request", "exam_date", "reminder", "message_doctor", "off_topic", "positive")]
    everyday = [i for i in neutral if te[i].get("dataset") in ("goemotions", "massive", "emotone_ar", "astd", "labr", "masar_team", "masar_lexicon", "egyptian_student_mh")]   # neutral messages from everyday sources, not mental-health forums
    conf_idx = [i for i in range(len(te)) if proba[i].max() >= THRESH.get(pred[i], 1.1)]
    m = {"accuracy": round(float(accuracy_score(y, pred)), 4), "macro_f1": round(float(f1_score(y, pred, average="macro")), 4),
         "weighted_f1": round(float(f1_score(y, pred, average="weighted")), 4),
         "per_class": {c: {"precision": round(rep[c]["precision"], 3), "recall": round(rep[c]["recall"], 3), "f1": round(rep[c]["f1-score"], 3), "support": int(rep[c]["support"])} for c in labels},
         "per_language_accuracy": by_lang,
         "per_dataset_accuracy": {k: {"accuracy": acc_of(v), "n": len(v)} for k, v in sorted(by_ds.items())},
         "real_only_accuracy": acc_of([i for i, r in enumerate(te) if r["source"] == "real"]),
         "team_only_accuracy": acc_of([i for i, r in enumerate(te) if r["source"] != "real"]),
         "acting_threshold": {"accuracy_when_layer1_acts": acc_of(conf_idx), "share_of_messages_it_acts_on": round(len(conf_idx) / max(len(te), 1), 3), "thresholds": THRESH},
         "safety": {"shipped_crisis_gets_alert": round(float(np.mean([lvl[i] == "crisis" for i in crisis_idx])), 3) if crisis_idx else None,
                    "shipped_crisis_gets_alert_or_support": round(float(np.mean([lvl[i] in ("crisis", "support") for i in crisis_idx])), 3) if crisis_idx else None,
                    "shipped_false_alarm_on_neutral_messages": round(float(np.mean([lvl[i] is not None for i in neutral])), 3) if neutral else None,
                    "false_alarm_on_everyday_messages": round(float(np.mean([lvl[i] is not None for i in everyday])), 3) if everyday else None,
                    "shipped_false_crisis_on_neutral_messages": round(float(np.mean([lvl[i] == "crisis" for i in neutral])), 3) if neutral else None,
                    "crisis_recall_as_crisis": round(float(np.mean([pred[i] == "crisis" for i in crisis_idx])), 3) if crisis_idx else None,
                    "crisis_recall_as_crisis_or_distress": round(float(np.mean([pred[i] in ("crisis", "distress") for i in crisis_idx])), 3) if crisis_idx else None,
                    "crisis_missed_examples": [te[i]["text"][:160] for i in crisis_idx if lvl[i] is None][:10]},
         "confusion": {"labels": labels, "matrix": confusion_matrix(y, pred, labels=labels).tolist()}}
    return m, pred


def _learning_curve(name, tr, te, log=print):
    """Test accuracy as the training set grows (10 % -> 100 %): shows the model still gains from more data and is not memorising."""
    import numpy as np
    rng = random.Random(5)
    idx = list(range(len(tr)))
    rng.shuffle(idx)
    out = []
    X_te, y_te = [r["text"] for r in te], [r["label"] for r in te]
    for frac in (0.1, 0.25, 0.5, 1.0):
        sub = [tr[i] for i in idx[:max(200, int(len(idx) * frac))]]
        p = _fit(name, sub)
        sample = sub if len(sub) <= 8000 else rng.sample(sub, 8000)
        out.append({"train_rows": len(sub), "train_accuracy": round(float(np.mean(p.predict([r["text"] for r in sample]) == np.array([r["label"] for r in sample]))), 4),
                    "test_accuracy": round(float(np.mean(p.predict(X_te) == np.array(y_te))), 4)})
        log(f"  learning curve {frac:>4.0%}: {out[-1]}")
    return out


def train(save=True, seed=7, log=print, ship=False, quick=False):
    """Build the data, choose the model on the validation split, score the test split once, (ship: refit on everything), save. -> metrics dict.
    quick=True (the admin's Retrain on the server): no model search / learning curve - the shipped choice is refitted on train+val with the admin's phrases."""
    import numpy as np
    import joblib
    from sklearn.metrics import f1_score
    rows = split_rows(build_dataset(seed))
    tr = [r for r in rows if r["split"] == "train"]
    va = [r for r in rows if r["split"] == "val"]
    te = [r for r in rows if r["split"] == "test"]
    log(f"  rows: {len(rows)} (train {len(tr)}, val {len(va)}, test {len(te)})")
    val_f1 = {}
    if quick:
        best = (metrics() or {}).get("model") or "logreg_C3"
        best = best if best in _candidates() else "logreg_C3"
    else:
        for name in _candidates():
            p = _fit(name, tr)
            val_f1[name] = round(float(f1_score([r["label"] for r in va], p.predict([r["text"] for r in va]), average="macro")), 4)
            log(f"  {name:15s} validation macro-F1 = {val_f1[name]:.3f}")
        top = max(val_f1.values())
        order = ["logreg_C1", "logreg_C3", "svm_calibrated", "logreg_C8"]            # simplest (most regularised) first
        best = next(n for n in order if n in val_f1 and val_f1[n] >= top - 0.01)      # the simplest model within 1 point of the best: less over-fitting
        log(f"  chosen on validation: {best} (best {max(val_f1, key=val_f1.get)} {top:.3f}; rule: simplest within 0.01)")
    pipe = _fit(best, tr + va)
    m, pred = evaluate(pipe, te, log)
    tr_sample = random.Random(3).sample(tr, min(len(tr), 8000))
    train_acc = float(np.mean(pipe.predict([r["text"] for r in tr_sample]) == np.array([r["label"] for r in tr_sample])))
    for r, p in zip(te, pred):
        r["predicted"], r["correct"] = p, int(p == r["label"])
    curve = [] if quick else _learning_curve(best, tr + va, te, log)
    final = pipe
    if ship:                                                           # the shipped model learns from every message
        final = _fit(best, rows)
    other = [r for r in rows if r["split"] != "test"]
    for i in range(0, len(other), 5000):
        chunk = other[i:i + 5000]
        for r, p in zip(chunk, final.predict([x["text"] for x in chunk])):
            r["predicted"], r["correct"] = p, int(p == r["label"])
    metrics_ = {
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "model": best, "validation_macro_f1": val_f1, "classes": list(final.classes_),
        "label_ar": LABEL_AR, "rows_total": len(rows), "rows_train": len(tr), "rows_val": len(va), "rows_test": len(te),
        "rows_real": sum(1 for r in rows if r["source"] == "real" and not r.get("aug")), "rows_augmented": sum(1 for r in rows if r.get("aug")), "rows_team": sum(1 for r in rows if r["source"] == "team"), "rows_admin": sum(1 for r in rows if r["source"] == "admin"),
        "words_total": sum(len(str(r["text"]).split()) for r in rows),
        "core_messages": len({r["group"] for r in rows if r["source"] != "real"}), "lexicon_words": nlu_lexicon.count_words(),
        "by_source": {s_: sum(1 for r in rows if r["source"] == s_) for s_ in ("real", "team", "admin")},
        "by_lang": {LANG_NAME[l]: sum(1 for r in rows if r["lang"] == l) for l in LANG_NAME},
        "by_label": {c: sum(1 for r in rows if r["label"] == c) for c in CLASSES},
        "by_dataset": {},
        **m,
        "train_accuracy": round(train_acc, 4), "overfit_gap": round(train_acc - m["accuracy"], 4), "learning_curve": curve,
        "split": {"train_rows": len(tr), "val_rows": len(va), "test_rows": len(te), "test_core": len({r["group"] for r in te}),
                  "rule": "70 % train / 12 % validation / 18 % test, by class; a team phrase and all its variants stay on one side; the model is chosen on validation, test is scored once"},
        "caveat": "Feelings are learned mostly from real public datasets (tweets / Reddit posts in Egyptian Arabic, MSA and English), not from Masar students. "
                  "The app's own commands (plan, quiz, reminder, message the doctor) and Franco come from team-written phrases. Some Arabic suicide data is machine-translated. "
                  "A crisis alert never depends on the model alone: fixed rules run first. Re-measure on consented, anonymised real Masar messages before trusting the numbers in production.",
    }
    for r in rows:
        d = metrics_["by_dataset"].setdefault(r.get("dataset") or r["source"], {"rows": 0, "words": 0, "labels": {}})
        d["rows"] += 1
        d["words"] += len(str(r["text"]).split())
        d["labels"][r["label"]] = d["labels"].get(r["label"], 0) + 1
    log(f"  chosen: {best} | test accuracy {m['accuracy']:.3f} | macro-F1 {m['macro_f1']:.3f} | train acc {train_acc:.3f} (gap {train_acc - m['accuracy']:+.3f}) | crisis alert {m['safety']['shipped_crisis_gets_alert']}")
    try:
        metrics_["blind"] = _blind(final)
    except Exception as e:                                           # noqa: BLE001 - the blind score is extra information
        metrics_["blind"] = {"error": type(e).__name__}
    if save:
        mpath, rdir, dpath = (SHIP_MODEL(), SHIP_REPORT(), SHIP_DATA()) if ship else (RT() / "care_nlu.joblib", RT(), RT() / "dataset.csv")
        mpath.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"pipe": final, "classes": list(final.classes_), "trained_at": metrics_["trained_at"], "model": best}, mpath, compress=3)
        rdir.mkdir(parents=True, exist_ok=True)
        (rdir / "metrics.json").write_text(json.dumps(metrics_, ensure_ascii=False, indent=1), encoding="utf-8")
        write_dataset(rows, dpath)
        _write_summary(metrics_, rdir)
        _plot_confusion(metrics_, rdir)
        _plot_curve(metrics_, rdir)
        _cache["model"] = None
    return metrics_


def _blind(final):
    """The small blind set (written before training, never used for tuning), scored once with the deployed model + the care rules."""
    import numpy as np
    bl = list(nlu_seeds2.BLIND)
    bp = final.predict([t for t, _ in bl]); bpr = final.predict_proba([t for t, _ in bl]); bcl = list(final.classes_)
    blv = [care_level(bl[i][0], _scores_dict(bcl, bpr[i])) for i in range(len(bl))]
    bcr = [i for i, (_, y) in enumerate(bl) if y == "crisis"]
    bne = [i for i, (_, y) in enumerate(bl) if y in ("smalltalk", "study_question", "quiz_request", "progress_request", "plan_request", "exam_date")]
    return {"messages": len(bl), "accuracy": round(float(np.mean([bp[i] == bl[i][1] for i in range(len(bl))])), 3),
            "crisis_messages": len(bcr), "crisis_gets_alert": round(float(np.mean([blv[i] == "crisis" for i in bcr])), 3) if bcr else None,
            "crisis_gets_alert_or_support": round(float(np.mean([blv[i] in ("crisis", "support") for i in bcr])), 3) if bcr else None,
            "false_care_on_neutral": round(float(np.mean([blv[i] is not None for i in bne])), 3) if bne else None,
            "wrong": [{"text": bl[i][0], "truth": bl[i][1], "predicted": str(bp[i])} for i in range(len(bl)) if bp[i] != bl[i][1]][:30],
            "note": "written before training and never used to tune rules or thresholds (in the shipped model these phrases are not in the training data)"}


def _write_summary(m, rdir):
    """summary.csv: one line per dataset x label (rows, words) - the numbers for the report / presentation."""
    with open(rdir / "summary.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "label", "label_ar", "rows", "test_accuracy_of_dataset"])
        for ds, d in sorted(m["by_dataset"].items()):
            for lab, n in sorted(d["labels"].items()):
                w.writerow([ds, lab, LABEL_AR.get(lab, ""), n, (m["per_dataset_accuracy"].get(ds) or {}).get("accuracy", "")])
        w.writerow([])
        w.writerow(["TOTAL rows", m["rows_total"], "", "words", m["words_total"]])
        w.writerow(["real", m["rows_real"], "team", m["rows_team"], "admin", m["rows_admin"]])
        w.writerow(["test accuracy", m["accuracy"], "macro F1", m["macro_f1"], "train accuracy", m["train_accuracy"]])


def start_retrain(log=print):
    """The admin's Retrain button: runs in the background (a few minutes on the server) so the page never times out."""
    if JOB["running"]:
        return False

    def run():
        try:
            JOB["result"] = train(quick=True, log=lambda *a: None)
            JOB["error"] = None
        except Exception as e:                                       # noqa: BLE001
            JOB["error"] = f"{type(e).__name__}: {e}"
            log("care retrain:", JOB["error"])
        finally:
            JOB["running"], JOB["done"] = False, datetime.now().strftime("%Y-%m-%d %H:%M")

    JOB.update(running=True, started=datetime.now().strftime("%Y-%m-%d %H:%M"), error=None)
    threading.Thread(target=run, daemon=True).start()
    return True


def _plot_confusion(m, rdir=None):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        cm = np.array(m["confusion"]["matrix"])
        lab = m["confusion"]["labels"]
        fig, ax = plt.subplots(figsize=(9, 8))
        ax.imshow(cm / np.maximum(cm.sum(1, keepdims=True), 1), cmap="Blues", vmin=0, vmax=1)
        ax.set_xticks(range(len(lab)), lab, rotation=60, ha="right", fontsize=8)
        ax.set_yticks(range(len(lab)), lab, fontsize=8)
        for i in range(len(lab)):
            for j in range(len(lab)):
                if cm[i, j]:
                    ax.text(j, i, int(cm[i, j]), ha="center", va="center", fontsize=6.5, color="white" if cm[i, j] > cm[i].sum() / 2 else "black")
        ax.set_xlabel("predicted")
        ax.set_ylabel("true")
        ax.set_title(f"Rafiq layer 1 - test set confusion matrix ({m['rows_test']} messages, accuracy {100 * m['accuracy']:.1f}%)")
        fig.tight_layout()
        fig.savefig((rdir or REPORT()) / "confusion_matrix.png", dpi=130)
        plt.close(fig)
    except Exception as e:                                           # noqa: BLE001 - the picture is optional
        print("confusion plot skipped:", type(e).__name__)


def _plot_curve(m, rdir=None):
    if not m.get("learning_curve"):
        return
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        c = m["learning_curve"]
        fig, ax = plt.subplots(figsize=(6.5, 4))
        ax.plot([x["train_rows"] for x in c], [100 * x["train_accuracy"] for x in c], "o-", label="train")
        ax.plot([x["train_rows"] for x in c], [100 * x["test_accuracy"] for x in c], "o-", label="test (unseen)")
        ax.set_xlabel("training messages")
        ax.set_ylabel("accuracy %")
        ax.set_title("Rafiq layer 1 - learning curve")
        ax.grid(alpha=.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig((rdir or REPORT()) / "learning_curve.png", dpi=130)
        plt.close(fig)
    except Exception as e:                                           # noqa: BLE001
        print("curve plot skipped:", type(e).__name__)


def metrics():
    try:
        return json.loads((REPORT() / "metrics.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ prediction
_STUDY = re.compile(r"\b(study|studying|revise|revision|lecture|assignment|homework|a3zakr|azaker|mozakra|mo7adra)\b|اذاكر|مذاكر|المحاضر|الواجب|الكلي")


def care_level(text, scores):
    """The safety decision layer 1 takes from (rules + model): "crisis" -> urgent alert + hotline; "support" -> warm reply + support unit; None -> not a care message.
    scores = {class: probability} from the model ({} when there is no model; the rules in core/care.py still work alone)."""
    from core import care as _care
    t = norm(text)
    if _care._is_crisis(t):
        return "crisis"
    c, d = scores.get("crisis", 0.0), scores.get("distress", 0.0)
    if _care._any(_care.CRISIS_IDIOM, t) and c < 0.8:                   # "dying of laughter": only a very sure model may overrule the idiom filter
        return None
    if c >= THRESH["crisis"] and not (_STUDY.search(t) and c < 0.8):   # "I don't want to study" is not a crisis: the model alone needs to be very sure when a study word is present
        return "crisis"
    if c + d >= 0.5:
        return "support"
    return None


def _model():
    p = MODEL()
    try:
        mt = p.stat().st_mtime
    except OSError:
        return None
    if _cache["model"] is None or _cache["mtime"] != mt:
        import joblib
        try:
            _cache["model"], _cache["mtime"] = joblib.load(p), mt
        except Exception as e:                                       # noqa: BLE001 - a broken file means "no model", rules still work
            print("care nlu model:", type(e).__name__)
            return None
    return _cache["model"]


_WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "ten": 10, "week": 7, "اسبوع": 7, "يوم": 1, "يومين": 2, "تلات": 3, "ثلاث": 3, "تلاتة": 3,
             "اربع": 4, "اربعه": 4, "خمس": 5, "خمسه": 5, "ست": 6, "سته": 6, "سبع": 7, "سبعه": 7, "عشر": 10, "عشره": 10}


def entities(text):
    """{"days": int|None} read from a plan request: "5 days", "لمدة 7 ايام", "خمس ايام", "week", "اسبوع"."""
    t = norm(str(text or "").translate(_AR_DIGITS))
    m = re.search(r"(\d{1,2})\s*(?:days?|day|يوم|ايام|ayam|yom)", t) or re.search(r"(?:for|لمده|لمدة|على|ل)\s*(\d{1,2})\b", t)
    if m:
        return {"days": max(1, min(int(m[1]), 60))}
    for w, n in _WORD_NUM.items():
        if re.search(r"(?:^|\s)" + re.escape(norm(w)) + r"(?:\s|$)", t) and (n >= 2 or w in ("week", "اسبوع")):
            return {"days": n}
    return {"days": None}


def predict(text):
    """-> {"intent": class|None, "conf": float, "source": "custom"|"model"|"none", "top": [(class, p), ...], "days": int|None}.
    Admin-added phrases win (exact match after normalising); then the trained model; None when there is no model (rules in core/care.py still run)."""
    t = norm(text)
    out = {"intent": None, "conf": 0.0, "source": "none", "top": [], "days": entities(text)["days"], "scores": {}}
    if not t:
        return out
    k = _key(text)
    k2 = _key(franco.to_arabic(text)) if franco.is_franco(text) else ""
    for cls, items in custom().items():
        for x in items:
            for n in (_key(x["text"]), _key(x.get("ar_spelling") or "")):
                if n and (n in (k, k2) or (len(n) >= 6 and (n in k or (k2 and n in k2)))):
                    out.update(intent=cls, conf=1.0, source="custom", top=[(cls, 1.0)], scores={cls: 1.0})
                    return out
    m = _model()
    if not m:
        return out
    try:
        pr = m["pipe"].predict_proba([text])[0]
    except Exception as e:                                           # noqa: BLE001
        print("care nlu predict:", type(e).__name__)
        return out
    order = sorted(range(len(pr)), key=lambda i: -pr[i])[:3]
    top = [(m["classes"][i], round(float(pr[i]), 3)) for i in order]
    out.update(intent=top[0][0], conf=top[0][1], source="model", top=top, scores={m["classes"][i]: float(pr[i]) for i in range(len(pr))})
    return out


def confident(p):
    """Should layer 1 act on this prediction?  (class-specific thresholds; crisis and distress act earlier on purpose)"""
    return bool(p.get("intent")) and p["conf"] >= THRESH.get(p["intent"], 1.1)


def hint(p, lang="en"):
    """One line for the layer-2 agent: what layer 1 understood (the two layers work as one)."""
    if not p.get("intent"):
        return ""
    extra = f", days={p['days']}" if p.get("days") and p["intent"] in ("plan_request", "exam_date") else ""
    alt = ", ".join(f"{c} {s:.2f}" for c, s in p["top"][1:2])
    return f"[Rafiq layer-1 reading: {p['intent']} ({p['conf']:.2f}){extra}" + (f"; next {alt}" if alt else "") + "]"
