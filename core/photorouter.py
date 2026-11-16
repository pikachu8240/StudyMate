"""Which course and lecture a photo of a slide (or of a question) comes from — the text half of the image model
(OCR text -> TF-IDF -> P(course) x P(lecture | course)), trained by scripts/train_image_model.py.
The CNN half needs TensorFlow, which the free host does not have; the text half gives almost all of the accuracy."""
import joblib

import config

_M = {}


def _model():
    if "m" not in _M:
        f = config.MODELS_DIR / "image_model" / "photo_router.joblib"
        _M["m"] = joblib.load(f) if f.exists() else None
    return _M["m"]


def guess(text, allowed=None):
    """{course, lecture, p} for the most likely lecture (only among `allowed` course codes when given) or None."""
    m = _model()
    if not m or not (text or "").strip():
        return None
    X = m["vectorizer"].transform([text])
    pc = m["course_model"].predict_proba(X)[0]
    best = None
    for j, c in enumerate(m["course_model"].classes_):
        if allowed is not None and c not in allowed:
            continue
        pl = m["lecture_models"][c].predict_proba(X)[0]
        k = pl.argmax()
        p = pc[j] * pl[k]
        if best is None or p > best["p"]:
            best = {"course": str(c), "lecture": int(m["lecture_models"][c].classes_[k].split("-L")[1]), "p": float(p), "p_course": float(pc[j])}
    return best
