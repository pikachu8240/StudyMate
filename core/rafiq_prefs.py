"""Per-person settings that Rafiq's agent obeys (not just the look of the page).

Stored server-side in data/agent_prefs.json so they follow the person to any device. They are given to the agent as plain text in its
system prompt and as defaults inside its tools, so they work with ANY model/provider (no provider feature is needed).

  reply_lang   auto | egy (Egyptian Arabic) | msa (Modern Standard Arabic) | en
  detail       short | normal | detailed
  study_time   any | morning | evening          (calendar sessions get 09:00 / 19:00)
  daily_min    0 (off) or 15..240 minutes a day (sets how many topics a day the plan holds)
  quiet_from / quiet_to   hour 0..23 or -1 (off): reminders from a doctor wait until the quiet hours end
  remember     keep the last turns of the chat as context (the plan and an open quiz are always kept)
  warn_level   doctor: a student below this level % is falling behind
  warn_days    doctor: this many days without activity = falling behind"""
import json
import threading
from datetime import datetime

import config

_LOCK = threading.Lock()
DEFAULTS = {"reply_lang": "auto", "detail": "normal", "study_time": "any", "daily_min": 0, "quiet_from": -1, "quiet_to": -1,
            "remember": True, "warn_level": 40, "warn_days": 7}
_CHOICES = {"reply_lang": ("auto", "egy", "msa", "en"), "detail": ("short", "normal", "detailed"), "study_time": ("any", "morning", "evening")}


def _file():
    return config.BASE_DIR / "data" / "agent_prefs.json"


def _load():
    try:
        return json.loads(_file().read_text(encoding="utf-8"))
    except Exception:                                            # noqa: BLE001
        return {}


def clean(raw):
    """Validate whatever came from a form: unknown keys dropped, numbers clamped, choices checked."""
    out = {}
    for k, v in (raw or {}).items():
        if k in _CHOICES:
            if v in _CHOICES[k]:
                out[k] = v
        elif k == "remember":
            out[k] = str(v).lower() in ("1", "true", "on", "yes")
        elif k in ("daily_min", "quiet_from", "quiet_to", "warn_level", "warn_days"):
            try:
                n = int(v)
            except (TypeError, ValueError):
                continue
            if k == "daily_min":
                n = 0 if n <= 0 else max(15, min(n, 240))
            elif k.startswith("quiet"):
                n = n if 0 <= n <= 23 else -1
            elif k == "warn_level":
                n = max(10, min(n, 90))
            else:
                n = max(2, min(n, 60))
            out[k] = n
    return out


def get(user):
    d = dict(DEFAULTS)
    d.update(clean(_load().get(user or "", {})))
    return d


def set_(user, raw):
    if not user:
        return get(user)
    with _LOCK:
        allp = _load()
        cur = dict(DEFAULTS)
        cur.update(clean(allp.get(user, {})))
        cur.update(clean(raw))
        allp[user] = cur
        f = _file()
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(allp, ensure_ascii=False), encoding="utf-8")
        tmp.replace(f)
    return cur


def in_quiet(p, hour=None):
    a, b = p.get("quiet_from", -1), p.get("quiet_to", -1)
    if a < 0 or b < 0 or a == b:
        return False
    h = datetime.now().hour if hour is None else hour
    return (a <= h < b) if a < b else (h >= a or h < b)


def prompt_lines(p, role="student"):
    """What the agent is told about this person's choices (empty = nothing to say)."""
    p = dict(DEFAULTS, **(p or {}))
    out = []
    lang = {"egy": "Reply in Egyptian Arabic (Arabic letters).", "msa": "Reply in Modern Standard Arabic (Fusha).", "en": "Reply in English."}.get(p["reply_lang"])
    if lang:
        out.append(lang + " This is the person's own setting: keep it even if they write in another language.")
    out.append({"short": "Detail: keep answers very short (2-3 lines); no extra tips.",
                "detailed": "Detail: give fuller explanations with steps and examples, still based on the slides."}.get(p["detail"], ""))
    if role == "student":
        if p["study_time"] != "any":
            out.append(f"The student prefers to study in the {p['study_time']}: mention it when you plan, sessions are put at that time.")
        if p["daily_min"]:
            out.append(f"The student's daily goal is {p['daily_min']} minutes: plans are sized to it and you may say so.")
    return " ".join(x for x in out if x)


# ---- reminders held back during the receiver's quiet hours -------------------------------------------------------------------
def _dfile():
    return config.BASE_DIR / "data" / "agent_deferred.json"


def defer(item):
    with _LOCK:
        try:
            rows = json.loads(_dfile().read_text(encoding="utf-8"))
        except Exception:                                        # noqa: BLE001
            rows = []
        rows.append(item)
        _dfile().parent.mkdir(parents=True, exist_ok=True)
        _dfile().write_text(json.dumps(rows[-500:], ensure_ascii=False), encoding="utf-8")


def flush(push, hour=None):
    """Send the held reminders whose receiver is no longer in quiet hours. Returns how many were sent."""
    with _LOCK:
        try:
            rows = json.loads(_dfile().read_text(encoding="utf-8"))
        except Exception:                                        # noqa: BLE001
            return 0
    keep, sent = [], 0
    allp = _load()
    for r in rows:
        p = dict(DEFAULTS)
        p.update(clean(allp.get(r["to"], {})))
        if in_quiet(p, hour):
            keep.append(r)
        else:
            push([r["to"]], r["kind"], r["title"], r["body"], r.get("link", ""))
            sent += 1
    if sent:
        with _LOCK:
            _dfile().write_text(json.dumps(keep, ensure_ascii=False), encoding="utf-8")
    return sent
