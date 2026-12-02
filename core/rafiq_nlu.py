"""Rafiq layer-1 understanding model: one small, trained classifier that reads what a student wrote (English / Arabic / Franco) and says what he
wants - or how he feels - WITHOUT any LLM or API key.  It is the "weak but always-on" layer; when the LLM agent (layer 2) is on, its prediction is
handed to the agent as a hint, so the two layers work as one.

  data     core/nlu_seeds.py (team-written core messages) + data/care_model/custom.json (phrases the admin adds)  -> grown into thousands of messages
  model    TF-IDF (word 1-2 grams + character 2-5 grams) -> Logistic Regression / Naive Bayes / calibrated linear SVM, chosen by grouped 5-fold CV
  honest   the held-out test set contains core messages the model never saw (split by core message, not by variant)
  files    models/care/care_nlu.joblib, data/care_model/dataset.csv, data/care_model/custom.json, data/care_model/replies.json, static/reports/care_nlu/metrics.json
"""
import csv
import json
import random
import re
import threading
from datetime import datetime

import config
from core import nlu_seeds, nlu_seeds2, nlu_lexicon
from core.care import norm

_lock = threading.Lock()
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
DIR = lambda: config.BASE_DIR / "data" / "care_model"
RT = lambda: DIR() / "runtime"                                                  # what the admin's "Retrain" writes (git-ignored, so `git pull` never conflicts)
SHIP_MODEL = lambda: config.BASE_DIR / "models" / "care" / "care_nlu.joblib"      # the model shipped in the repo (built by scripts/train_care_nlu.py / the notebook)
SHIP_REPORT = lambda: config.BASE_DIR / "static" / "reports" / "care_nlu"
SHIP_DATA = lambda: config.BASE_DIR / "data" / "care_model" / "dataset.csv"
MODEL = lambda: RT() / "care_nlu.joblib" if (RT() / "care_nlu.joblib").exists() else SHIP_MODEL()
REPORT = lambda: RT() if (RT() / "metrics.json").exists() else SHIP_REPORT()
DATASET = lambda: RT() / "dataset.csv" if (RT() / "dataset.csv").exists() else SHIP_DATA()
CLASSES = nlu_seeds.CLASSES
LANG_NAME = {"en": "English", "ar": "Arabic", "fr": "Franco"}
# how sure the model must be before layer 1 acts on its own (the safety classes act earlier on purpose)
THRESH = {"crisis": 0.45, "distress": 0.45, "sick_tired": 0.5, "exam_stress": 0.5, "unmotivated": 0.5, "positive": 0.55, "plan_request": 0.55}
_cache = {"model": None, "mtime": None}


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
    """Phrases the admin added: {"class": [{"text":..., "lang":...}]}."""
    c = _load("custom.json", {})
    return {k: [x for x in v if isinstance(x, dict) and x.get("text")] for k, v in c.items() if k in CLASSES and isinstance(v, list)}


def add_custom(cls, text, lang="ar"):
    text = re.sub(r"\s+", " ", str(text or "")).strip()[:200]
    if cls not in CLASSES or len(text) < 2:
        return False
    with _lock:
        c = custom()
        if any(norm(x["text"]) == norm(text) for x in c.get(cls, [])):
            return False
        c.setdefault(cls, []).append({"text": text, "lang": lang if lang in LANG_NAME else "ar", "added": datetime.now().strftime("%Y-%m-%d %H:%M")})
        _save("custom.json", c)
    return True


def remove_custom(cls, text):
    with _lock:
        c = custom()
        before = len(c.get(cls, []))
        c[cls] = [x for x in c.get(cls, []) if x["text"] != text]
        _save("custom.json", c)
    return len(c[cls]) < before


def replies():
    """Admin-edited reply texts: {"class": {"en": ..., "ar": ...}}. Empty -> built-in defaults (REPLY below)."""
    r = _load("replies.json", {})
    return {k: v for k, v in r.items() if isinstance(v, dict)}


def set_reply(cls, en, ar):
    if cls not in REPLY_CLASSES:
        return False
    with _lock:
        r = replies()
        if en.strip() or ar.strip():
            r[cls] = {"en": en.strip()[:900], "ar": ar.strip()[:900]}
        else:
            r.pop(cls, None)
        _save("replies.json", r)
    return True


# ------------------------------------------------------------------ built-in replies for the classes layer 1 answers by itself
REPLY = {
    "exam_stress": ("Exam pressure is real, and feeling it means you care. Let's make it smaller: pick the weakest topic, study it for 25 minutes, then rest 5.\n"
                    "• Tell me the course and how many days you have and I'll build you a plan right now.\n• Short, steady sessions beat one panic night.",
                    "ضغط الامتحانات حقيقي، وإنك حاسس بيه معناه إنك مهتم. خلينا نصغّره: اختار أضعف موضوع، ذاكره 25 دقيقة وارتاح 5.\n"
                    "• قولي اسم المادة وفاضل كام يوم وأنا أعملك خطة دلوقتي.\n• جلسات قصيرة ومنتظمة أحسن من ليلة ذعر."),
    "unmotivated": ("It happens to everyone — the hardest part is starting. Try the 5-minute rule: open one lecture and read only the first slide.\n"
                    "• Want me to build a small plan so you know exactly what to do first? Tell me the course and the days you have.",
                    "ده بيحصل مع الكل — أصعب حاجة هي البداية. جرّب قاعدة الخمس دقايق: افتح محاضرة واحدة واقرا أول سلايد بس.\n"
                    "• تحب أعملك خطة صغيرة عشان تعرف تبدأ بإيه؟ قولي اسم المادة وعدد الأيام."),
    "positive": ("That's wonderful to hear — well done! Keep that momentum going. Want a quick quiz to lock it in, or a plan for the next topic?",
                 "ده خبر جميل — برافو عليك! كمّل بنفس الحماس. تحب كويز سريع يثبّت المعلومة، ولا خطة للموضوع الجاي؟"),
    "plan_made": ("Done — I built a {n}-day plan for {course}{cal}:\n{days}\nStart with the first day today; I'll adjust it if you tell me what changed.",
                  "تمام — عملتلك خطة {n} أيام لمادة {course}{cal}:\n{days}\nابدأ بأول يوم النهاردة، ولو حصل تغيير قولي وأنا أعدّلها."),
    "plan_ask_course": ("Sure — which course is it for? {courses}", "تمام — لأنهي مادة؟ {courses}"),
}
REPLY_CLASSES = ("exam_stress", "unmotivated", "positive")


def reply_text(cls, lang):
    r = replies().get(cls)
    if r and (r.get(lang) or "").strip():
        return r[lang]
    en, ar = REPLY[cls]
    return ar if lang == "ar" else en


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


def build_dataset(seed=7, per_core=5, with_custom=True):
    """-> list of {"text","label","lang","group","source"}.  Each core message becomes about `per_core` variants (openers, closers, typos, slot values)."""
    rng = random.Random(seed)
    rows, gid = [], 0
    cores = []
    for cls, langs in nlu_seeds.SEEDS.items():
        for lang, items in langs.items():
            for t in items:
                cores.append((cls, lang, t, "seed"))
    if with_custom:
        for cls, items in custom().items():
            for x in items:
                cores.append((cls, x.get("lang", "ar"), x["text"], "admin"))
    for cls, lang, tpl, src in cores:
        gid += 1
        seen = set()
        for k in range(per_core):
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
                rows.append({"text": t, "label": cls, "lang": lang, "group": gid, "source": src})
    for cls, langs in nlu_lexicon.LEXICON.items():                      # every feeling WORD is its own group: the report measures unseen words
        for lang, words in langs.items():
            frames = nlu_lexicon.FRAMES[cls][lang]
            for w in words:
                gid += 1
                for fr in rng.sample(frames, min(3, len(frames))):
                    t = re.sub(r"\s+", " ", fr.replace("{w}", w)).strip()
                    rows.append({"text": t, "label": cls, "lang": lang, "group": gid, "source": "lexicon"})
    return rows


def write_dataset(rows, path=None):
    p = path or (RT() / "dataset.csv")
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "lang", "group", "source"])
        w.writeheader()
        w.writerows(rows)
    return p


# ------------------------------------------------------------------ training
def _features():
    from sklearn.pipeline import FeatureUnion
    from sklearn.feature_extraction.text import TfidfVectorizer
    return FeatureUnion([("w", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), preprocessor=norm, sublinear_tf=True, min_df=1)),
                         ("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), preprocessor=norm, sublinear_tf=True, min_df=1))])


def _candidates():
    from sklearn.pipeline import Pipeline
    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.svm import LinearSVC
    from sklearn.calibration import CalibratedClassifierCV
    return {"logreg": Pipeline([("f", _features()), ("m", LogisticRegression(C=20, max_iter=2000, class_weight="balanced"))]),
            "naive_bayes": Pipeline([("f", _features()), ("m", MultinomialNB(alpha=0.05))]),
            "svm_calibrated": Pipeline([("f", _features()), ("m", CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced"), cv=3))])}


def split_groups(rows, test_frac=0.25, seed=11):
    """Hold out whole core messages (all their variants) so the test set is unseen wording, class by class."""
    rng = random.Random(seed)
    by = {}
    for r in rows:
        by.setdefault(r["label"], set()).add(r["group"])
    test = set()
    for cls, g in by.items():
        g = sorted(g)
        rng.shuffle(g)
        test |= set(g[:max(1, int(len(g) * test_frac))])
    return [r for r in rows if r["group"] not in test], [r for r in rows if r["group"] in test]


def train(save=True, seed=7, log=print, ship=False):
    """Build the data, pick the model by grouped CV on the training part, report on the held-out part, refit on everything, save. -> metrics dict."""
    import numpy as np
    import joblib
    from sklearn.model_selection import GroupKFold
    from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
    rows = build_dataset(seed)
    tr, te = split_groups(rows)
    X_tr, y_tr, g_tr = [r["text"] for r in tr], [r["label"] for r in tr], [r["group"] for r in tr]
    X_te, y_te = [r["text"] for r in te], [r["label"] for r in te]
    cv = {}
    for name, pipe in _candidates().items():
        scores = []
        for a, b in GroupKFold(n_splits=5).split(X_tr, y_tr, g_tr):
            pipe.fit([X_tr[i] for i in a], [y_tr[i] for i in a])
            p = pipe.predict([X_tr[i] for i in b])
            scores.append(f1_score([y_tr[i] for i in b], p, average="macro"))
        cv[name] = round(float(np.mean(scores)), 4)
        log(f"  {name:15s} grouped 5-fold CV macro-F1 = {cv[name]:.3f}")
    best = max(cv, key=cv.get)
    pipe = _candidates()[best].fit(X_tr, y_tr)
    pred = pipe.predict(X_te)
    proba = pipe.predict_proba(X_te)
    labels = list(pipe.classes_)
    rep = classification_report(y_te, pred, labels=labels, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_te, pred, labels=labels)
    lang_acc = {}
    for lg in LANG_NAME:
        idx = [i for i, r in enumerate(te) if r["lang"] == lg]
        lang_acc[LANG_NAME[lg]] = round(float(np.mean([pred[i] == y_te[i] for i in idx])), 4) if idx else None
    # safety numbers: a crisis message must not be missed; an idiom ("dying of laughter") must not raise the alarm
    from core import care as _care
    crisis_idx = [i for i, y in enumerate(y_te) if y == "crisis"]
    classes_list = list(pipe.classes_)
    ci = classes_list.index("crisis")
    combined = float(np.mean([bool(_care._is_crisis(norm(te[i]["text"]))) or proba[i][ci] >= THRESH["crisis"] for i in crisis_idx])) if crisis_idx else None
    rules_only = float(np.mean([bool(_care._is_crisis(norm(te[i]["text"]))) for i in crisis_idx])) if crisis_idx else None
    sc = lambda i: {classes_list[j]: float(proba[i][j]) for j in range(len(classes_list))}
    lvl = [care_level(te[i]["text"], sc(i)) for i in range(len(te))]
    reaches = float(np.mean([lvl[i] in ("crisis", "support") for i in crisis_idx])) if crisis_idx else None
    alarmed_as_crisis = float(np.mean([lvl[i] == "crisis" for i in crisis_idx])) if crisis_idx else None
    neutral = [i for i, y in enumerate(y_te) if y in ("smalltalk", "study_question", "quiz_request", "progress_request", "plan_request", "exam_date")]
    false_alarm_shipped = float(np.mean([lvl[i] is not None for i in neutral])) if neutral else None
    false_crisis_shipped = float(np.mean([lvl[i] == "crisis" for i in neutral])) if neutral else None
    conf_idx = [i for i in range(len(te)) if proba[i].max() >= THRESH.get(pred[i], 1.1)]
    conf_acc = float(np.mean([pred[i] == y_te[i] for i in conf_idx])) if conf_idx else None
    conf_cov = len(conf_idx) / max(len(te), 1)
    crisis_missed = [te[i]["text"] for i in crisis_idx if pred[i] not in ("crisis", "distress")]
    crisis_recall_strict = float(np.mean([pred[i] == "crisis" for i in crisis_idx])) if crisis_idx else None
    crisis_recall_safe = float(np.mean([pred[i] in ("crisis", "distress") for i in crisis_idx])) if crisis_idx else None
    small_idx = [i for i, y in enumerate(y_te) if y == "smalltalk"]
    false_alarm = float(np.mean([pred[i] in ("crisis", "distress") for i in small_idx])) if small_idx else None
    metrics = {
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "model": best, "cv_macro_f1": cv, "classes": labels,
        "rows_total": len(rows), "rows_train": len(tr), "rows_test": len(te),
        "core_messages": len({r["group"] for r in rows}), "core_test": len({r["group"] for r in te}),
        "by_source": {s: sum(1 for r in rows if r["source"] == s) for s in ("seed", "lexicon", "admin")}, "lexicon_words": nlu_lexicon.count_words(),
        "by_lang": {LANG_NAME[l]: sum(1 for r in rows if r["lang"] == l) for l in LANG_NAME},
        "accuracy": round(float(accuracy_score(y_te, pred)), 4), "macro_f1": round(float(f1_score(y_te, pred, average="macro")), 4),
        "per_class": {c: {"precision": round(rep[c]["precision"], 3), "recall": round(rep[c]["recall"], 3), "f1": round(rep[c]["f1-score"], 3), "support": int(rep[c]["support"])} for c in labels},
        "per_language_accuracy": lang_acc,
        "acting_threshold": {"accuracy_when_layer1_acts": round(conf_acc, 3) if conf_acc is not None else None, "share_of_messages_it_acts_on": round(conf_cov, 3), "thresholds": THRESH},
        "safety": {"shipped_crisis_gets_alert": round(alarmed_as_crisis, 3) if alarmed_as_crisis is not None else None,
                   "shipped_crisis_gets_alert_or_support": round(reaches, 3) if reaches is not None else None,
                   "shipped_false_alarm_on_neutral_messages": round(false_alarm_shipped, 3) if false_alarm_shipped is not None else None,
                   "shipped_false_crisis_on_neutral_messages": round(false_crisis_shipped, 3) if false_crisis_shipped is not None else None,
                   "crisis_recall_rules_only": round(rules_only, 3) if rules_only is not None else None, "crisis_recall_rules_plus_model": round(combined, 3) if combined is not None else None,
                   "crisis_recall_as_crisis": round(crisis_recall_strict, 3) if crisis_recall_strict is not None else None,
                   "crisis_recall_as_crisis_or_distress": round(crisis_recall_safe, 3) if crisis_recall_safe is not None else None,
                   "crisis_missed_examples": [te[i]["text"] for i in crisis_idx if lvl[i] is None][:10], "model_alone_missed_examples": crisis_missed[:6], "idiom_false_alarm_rate": round(false_alarm, 3) if false_alarm is not None else None},
        "confusion": {"labels": labels, "matrix": cm.tolist()},
        "caveat": "The data is written by the project team (core messages grown by templates), not collected from real students. Test messages are unseen core messages, "
                  "but numbers on real student text will be lower. Retrain on anonymised, consented real messages before trusting it in production.",
    }
    log(f"  chosen: {best} | held-out accuracy {metrics['accuracy']:.3f} | macro-F1 {metrics['macro_f1']:.3f} | crisis recall {metrics['safety']['crisis_recall_as_crisis']}")
    final = _candidates()[best].fit([r["text"] for r in rows], [r["label"] for r in rows])        # deployed model sees everything
    # blind set: written before this round's training, never used for tuning; scored once with the deployed model + the shipped care rules
    try:
        bl = [(t, y) for t, y in nlu_seeds2.BLIND if norm(t) not in {norm(r["text"]) for r in rows}]
        bp = final.predict([t for t, _ in bl]); bpr = final.predict_proba([t for t, _ in bl]); bcl = list(final.classes_)
        bsc = lambda i: {bcl[j]: float(bpr[i][j]) for j in range(len(bcl))}
        blv = [care_level(bl[i][0], bsc(i)) for i in range(len(bl))]
        bcr = [i for i, (_, y) in enumerate(bl) if y == "crisis"]
        bne = [i for i, (_, y) in enumerate(bl) if y in ("smalltalk", "study_question", "quiz_request", "progress_request", "plan_request", "exam_date")]
        metrics["blind"] = {"messages": len(bl), "accuracy": round(float(np.mean([bp[i] == bl[i][1] for i in range(len(bl))])), 3),
                            "crisis_messages": len(bcr), "crisis_gets_alert": round(float(np.mean([blv[i] == "crisis" for i in bcr])), 3) if bcr else None,
                            "crisis_gets_alert_or_support": round(float(np.mean([blv[i] in ("crisis", "support") for i in bcr])), 3) if bcr else None,
                            "false_care_on_neutral": round(float(np.mean([blv[i] is not None for i in bne])), 3) if bne else None,
                            "wrong": [{"text": bl[i][0], "truth": bl[i][1], "predicted": str(bp[i])} for i in range(len(bl)) if bp[i] != bl[i][1]][:30],
                            "note": "written before training and never used to tune rules or thresholds"}
    except Exception as e:                                           # noqa: BLE001 - the blind score is extra information
        metrics["blind"] = {"error": type(e).__name__}
    metrics["split"] = {"train_rows": len(tr), "test_rows": len(te), "train_core": len({r["group"] for r in tr}), "test_core": len({r["group"] for r in te}),
                        "rule": "grouped by core message / feeling word: every variant of a message is on one side only (75 % / 25 %)"}
    if save:
        mpath, rdir, dpath = (SHIP_MODEL(), SHIP_REPORT(), SHIP_DATA()) if ship else (RT() / "care_nlu.joblib", RT(), RT() / "dataset.csv")
        mpath.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"pipe": final, "classes": list(final.classes_), "trained_at": metrics["trained_at"], "model": best}, mpath)
        rdir.mkdir(parents=True, exist_ok=True)
        (rdir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding="utf-8")
        write_dataset(rows, dpath)
        _plot_confusion(metrics, rdir)
        _cache["model"] = None
    return metrics


def _plot_confusion(m, rdir=None):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        cm = np.array(m["confusion"]["matrix"])
        lab = m["confusion"]["labels"]
        fig, ax = plt.subplots(figsize=(7.5, 6.5))
        ax.imshow(cm / np.maximum(cm.sum(1, keepdims=True), 1), cmap="Blues", vmin=0, vmax=1)
        ax.set_xticks(range(len(lab)), lab, rotation=60, ha="right", fontsize=8)
        ax.set_yticks(range(len(lab)), lab, fontsize=8)
        for i in range(len(lab)):
            for j in range(len(lab)):
                if cm[i, j]:
                    ax.text(j, i, int(cm[i, j]), ha="center", va="center", fontsize=7, color="white" if cm[i, j] > cm[i].sum() / 2 else "black")
        ax.set_title("Rafiq layer-1 model: held-out confusion matrix (rows = truth)")
        fig.tight_layout()
        fig.savefig((rdir or REPORT()) / "confusion_matrix.png", dpi=130)
        plt.close(fig)
    except Exception as e:                                           # noqa: BLE001 - the picture is optional
        print("confusion plot skipped:", type(e).__name__)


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
    for cls, items in custom().items():
        for x in items:
            n = norm(x["text"])
            if n and (t == n or (len(n) >= 6 and n in t)):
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
