"""Storage quota: how much space each student / doctor may use, set by the admin (data/quota.json).

Everything a person stores counts: their own study files ("My files"), files sent in Chat, photos / documents kept from Rafiq, and for a doctor
the course folders registered under his name. 0 MB = unlimited. A per-person value overrides the default for students or doctors.
The main admin is never limited. The page /storage shows who uses what and the whole site's disk use (to plan a bigger hosting plan)."""
import json
import threading
import time

import config

FILE = lambda: config.BASE_DIR / "data" / "quota.json"
_lock = threading.Lock()
DEFAULTS = {"student_mb": 5120, "doctor_mb": 20480, "site_mb": 0}        # 5 GB per student, 20 GB per doctor, site plan size (0 = not set)
MB = 1024 * 1024
_size_cache = {}


def _load():
    try:
        d = json.loads(FILE().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    return {"defaults": {**DEFAULTS, **{k: v for k, v in (d.get("defaults") or {}).items() if k in DEFAULTS and isinstance(v, int)}},
            "users": {k: v for k, v in (d.get("users") or {}).items() if isinstance(v, int)}}


def _save(d):
    f = FILE()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


def settings():
    return _load()


def _mb(v):
    try:
        return max(0, min(int(float(v)), 10_000_000))
    except (TypeError, ValueError):
        return None


def set_defaults(student_mb=None, doctor_mb=None, site_mb=None):
    with _lock:
        d = _load()
        for k, v in (("student_mb", student_mb), ("doctor_mb", doctor_mb), ("site_mb", site_mb)):
            n = _mb(v) if v not in (None, "") else None
            if n is not None:
                d["defaults"][k] = n
        _save(d)


def set_user(key, mb):
    """A limit for one person; mb '' / None removes the override (the default applies again)."""
    with _lock:
        d = _load()
        n = _mb(mb) if mb not in (None, "") else None
        if n is None:
            d["users"].pop(key, None)
        else:
            d["users"][key] = n
        _save(d)


def limit_mb(key):
    """MB this person may use; 0 = unlimited."""
    if not key or key == "d:master":
        return 0
    d = _load()
    if key in d["users"]:
        return d["users"][key]
    return d["defaults"]["student_mb" if key.startswith("s:") else "doctor_mb"]


def limit_bytes(key):
    return limit_mb(key) * MB


def _dir_size(p):
    if not p.exists():
        return 0
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def _cached(tag, fn, ttl=30):
    now = time.time()
    hit = _size_cache.get(tag)
    if hit and now - hit[0] < ttl:
        return hit[1]
    v = fn()
    _size_cache[tag] = (now, v)
    return v


def chat_bytes(key):
    from core import chat
    total = 0
    for th in chat._read()["threads"].values():
        for m in th.get("msgs", []):
            if m.get("from") == key and m.get("file"):
                total += int(m["file"].get("size") or 0)
    return total


def usage_bytes(key):
    """Bytes this person uses now (not cached: used when an upload is checked)."""
    from core import myfiles, uploads
    total = chat_bytes(key)
    if key.startswith("s:"):
        total += myfiles.used_bytes(key[2:])
    try:
        total += sum(int(r.get("size") or 0) for r in uploads.of(key))
    except Exception:                                              # noqa: BLE001
        pass
    if key.startswith("d:") and key != "d:master":
        for c in config.list_courses():
            if c["meta"].get("owner") == key[2:]:
                total += _dir_size(config.BASE_DIR / "data" / c["code"])
    return total


def allows(key, add_bytes=0):
    lim = limit_bytes(key)
    return lim == 0 or usage_bytes(key) + int(add_bytes) <= lim


def site_bytes():
    return _cached("site", lambda: _dir_size(config.BASE_DIR / "data"))
