"""'This answer is wrong' reports from Rafiq's chat. Only the question, Rafiq's answer and what the model read are kept, NEVER who sent it.
The admin sees them on the care-model page and can teach the right class with one click (the phrase is added to the training data) or drop them."""
import json
import re
import secrets
import threading
from datetime import datetime

import config

FILE = lambda: config.BASE_DIR / "data" / "rafiq_feedback.json"
_LOCK = threading.Lock()
KEEP = 400


def _load():
    try:
        return json.loads(FILE().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _save(rows):
    FILE().parent.mkdir(parents=True, exist_ok=True)
    FILE().write_text(json.dumps(rows[-KEEP:], ensure_ascii=False), encoding="utf-8")


def add(question, answer, intent="", layer=None):
    q = re.sub(r"\s+", " ", str(question or "")).strip()[:300]
    if len(q) < 2:
        return None
    with _LOCK:
        rows = _load()
        dup = next((r for r in rows if r["status"] == "open" and r["q"] == q), None)
        if dup:
            dup["count"] = dup.get("count", 1) + 1
            _save(rows)
            return dup
        r = {"id": secrets.token_hex(4), "t": datetime.now().strftime("%Y-%m-%d %H:%M"), "q": q, "answer": re.sub(r"\s+", " ", str(answer or "")).strip()[:300],
             "intent": str(intent or ""), "layer": layer, "count": 1, "status": "open"}
        rows.append(r)
        _save(rows)
        return r


def open_rows():
    return [r for r in reversed(_load()) if r["status"] == "open"]


def resolve(fid, status="done"):
    with _LOCK:
        rows = _load()
        for r in rows:
            if r["id"] == fid:
                r["status"] = status
                _save(rows)
                return r
    return None


def get(fid):
    return next((r for r in _load() if r["id"] == fid), None)
