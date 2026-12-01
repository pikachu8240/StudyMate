"""What the agent remembers about one user between messages: the goal, the current plan, the open quiz, the Monitor
suggestions waiting for the doctor's approval, and the last few turns of the conversation.
One small JSON file per user in data/agent/ (git-ignored, kept by the site backup)."""
import json
import re
import threading

import config

_LOCK = threading.Lock()
HISTORY = 8                     # last messages sent back to the model as context


def _dir():
    return config.BASE_DIR / "data" / "agent"


def _file(user):
    return _dir() / (re.sub(r"[^A-Za-z0-9_-]", "_", user or "anon") + ".json")


def load(user):
    try:
        d = json.loads(_file(user).read_text(encoding="utf-8"))
    except Exception:                                    # noqa: BLE001
        d = {}
    d.setdefault("goal", "")
    d.setdefault("plan", None)
    d.setdefault("quiz", None)
    d.setdefault("pending", {})
    d.setdefault("history", [])
    return d


def save(user, d):
    with _LOCK:
        _dir().mkdir(parents=True, exist_ok=True)
        f = _file(user)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        tmp.replace(f)


def remember_turn(user, question, answer):
    d = load(user)
    d["history"] = (d["history"] + [{"role": "user", "content": question[:600]}, {"role": "assistant", "content": answer[:900]}])[-HISTORY:]
    save(user, d)


def forget(user):
    try:
        _file(user).unlink()
    except FileNotFoundError:
        pass
