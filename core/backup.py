"""Backups.

* **Site backup** (main administrator): one zip of everything that is NOT in git — the activity log (`logs.db`, copied with
  SQLite's own backup so it is never half-written), accounts, chats, notifications, badges, exam attempts, student files,
  avatars, Rafiq conversations … Made automatically once a day (first request of the day) and on demand.
  The last 7 daily copies and the last 5 hand-made copies are kept.
* **Personal backup** (every signed-in person, different by role): only that person's own data. One automatic copy a day
  (first visit of the day), the last 7 kept; a full copy (with the files he uploaded) can be downloaded at any time.
  - student: account, his log rows, saved questions, exam attempts, exam dates, notifications, chats, Rafiq, My files list
  - doctor / admin: account, his courses (exam banks, attempts, log rows), his announcements, notifications, chats, Rafiq
Backups live in `backups/` (git-ignored).
"""
import io
import json
import re
import shutil
import sqlite3
import tempfile
import threading
import zipfile
from datetime import datetime
from pathlib import Path

import config

KEEP_AUTO, KEEP_MANUAL, KEEP_USER = 7, 5, 7
_LOCK = threading.Lock()
_done_today = set()          # (key, day) already checked in this process

# course content that is in git (rebuilt from the repository) — not copied
_SKIP_DIRS = {"lectures", "slides", "videos", "ocr_cache", "question_bank_source", "__pycache__"}


def base():
    return config.BASE_DIR


def root():
    return base() / "backups"


def _now():
    try:
        from zoneinfo import ZoneInfo
        import os
        return datetime.now(ZoneInfo(os.environ.get("STUDYMATE_TZ", "Africa/Cairo"))).replace(tzinfo=None)
    except Exception:                                            # noqa: BLE001
        return datetime.now()


def safe(key):
    return re.sub(r"[^A-Za-z0-9_-]", "_", key)


# ------------------------------------------------------------------ helpers
def _sqlite_copy(src):
    """A consistent copy of a live SQLite file (bytes) or None."""
    if not src.exists():
        return None
    tmp = Path(tempfile.mkdtemp()) / "copy.db"
    try:
        a, b = sqlite3.connect(src, timeout=30), sqlite3.connect(tmp)
        with b:
            a.backup(b)
        a.close(); b.close()
        return tmp.read_bytes()
    finally:
        shutil.rmtree(tmp.parent, ignore_errors=True)


def _json(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:                                            # noqa: BLE001
        return default


def _list(folder, pattern):
    if not folder.exists():
        return []
    out = []
    for f in sorted(folder.glob(pattern)):
        try:
            st = f.stat()
        except OSError:
            continue
        m = re.match(r".*?_(\d{4}-\d{2}-\d{2})_(\d{4})\d{0,2}(?:_(auto|manual))?\.zip$", f.name)
        out.append({"name": f.name, "size": st.st_size, "kind": (m.group(3) if m and m.group(3) else "auto"),
                    "when": (m.group(1) + " " + m.group(2)[:2] + ":" + m.group(2)[2:]) if m else ""})
    return sorted(out, key=lambda x: x["name"], reverse=True)


def _prune(folder, pattern, keep):
    files = sorted(folder.glob(pattern), key=lambda f: f.name, reverse=True)
    for f in files[keep:]:
        try:
            f.unlink()
        except OSError:
            pass


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024


# ------------------------------------------------------------------ site backup
def site_files():
    """(path in zip, real path) of every file the site backup holds."""
    b, d = base(), base() / "data"
    out = []
    for name in ("logs.xlsx",):
        if (b / name).exists():
            out.append((name, b / name))
    if d.exists():
        for f in d.rglob("*"):
            if not f.is_file():
                continue
            rel = f.relative_to(d)
            parts = rel.parts
            if any(p in _SKIP_DIRS for p in parts):
                continue
            if len(parts) > 1 and (d / parts[0] / "course.json").exists():
                # inside a course folder: keep only its settings and exams (the rest is in git)
                if not (parts[1] in ("exams", "course.json", "videos.json")):
                    continue
            if f.suffix in (".pyc",):
                continue
            out.append(("data/" + rel.as_posix(), f))
    return out


def make_site(kind="auto"):
    """Write a site backup zip, prune old ones, return its info."""
    with _LOCK:
        folder = root() / "site"
        folder.mkdir(parents=True, exist_ok=True)
        now = _now()
        name = f"site_{now:%Y-%m-%d_%H%M%S}_{kind}.zip"
        while (folder / name).exists():                          # two copies in the same second: never overwrite one
            from datetime import timedelta
            now += timedelta(seconds=1)
            name = f"site_{now:%Y-%m-%d_%H%M%S}_{kind}.zip"
        files = site_files()
        db = _sqlite_copy(base() / "logs.db")
        tmp = folder / (name + ".part")
        n = 0
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            if db is not None:
                z.writestr("logs.db", db); n += 1
            for arc, real in files:
                try:
                    z.write(real, arc); n += 1
                except OSError:
                    pass
            z.writestr("BACKUP.json", json.dumps({"made": now.isoformat(timespec="minutes"), "kind": kind, "files": n,
                                                  "restore": "unzip into the StudyMate folder (logs.db and data/) and reload the web app"}, indent=1))
        tmp.replace(folder / name)
        _prune(folder, "site_*_auto.zip", KEEP_AUTO)
        _prune(folder, "site_*_manual.zip", KEEP_MANUAL)
        return {"name": name, "files": n, "size": (folder / name).stat().st_size}


def list_site():
    return _list(root() / "site", "site_*.zip")


def site_path(name):
    """Real path of a site backup by name (only names that list_site() shows)."""
    if not re.fullmatch(r"site_[\d_-]+_(auto|manual)\.zip", name or ""):
        return None
    p = root() / "site" / name
    return p if p.exists() else None


def delete_site(name):
    p = site_path(name)
    if p:
        p.unlink()
        return True
    return False


def restore_site(name):
    """Put a site backup back (a fresh 'manual' copy of the current state is made first). Returns the safety copy name."""
    p = site_path(name)
    if not p:
        raise FileNotFoundError(name)
    safety = make_site("manual")["name"]
    with zipfile.ZipFile(p) as z:
        for info in z.infolist():
            arc = info.filename
            if arc == "BACKUP.json" or arc.endswith("/"):
                continue
            if not (arc == "logs.db" or arc == "logs.xlsx" or arc.startswith("data/")) or ".." in Path(arc).parts:
                continue
            dest = base() / arc
            dest.parent.mkdir(parents=True, exist_ok=True)
            if arc == "logs.db":
                for extra in ("logs.db-wal", "logs.db-shm"):
                    try:
                        (base() / extra).unlink()
                    except OSError:
                        pass
            with z.open(info) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
    return safety


def last_site():
    s = list_site()
    return s[0] if s else None


# ------------------------------------------------------------------ personal backup
def _log_rows(match):
    """{sheet: [rows]} of the activity log rows `match(sheet, row)` keeps."""
    from core import logger
    out = {}
    for sheet in logger.SHEETS:
        try:
            rows = [r for r in logger.read_sheet(sheet) if match(sheet, r)]
        except Exception:                                        # noqa: BLE001
            rows = []
        if rows:
            out[sheet] = rows
    return out


def _csv(rows):
    import csv
    buf = io.StringIO()
    cols = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in cols})
    return "﻿" + buf.getvalue()


def _mentions(key):
    """Notifications and chats of one person."""
    d = base() / "data"
    notes = [n for n in (_json(d / "notifications.json", []) or []) if key in (n.get("to") or [])]
    ch = _json(d / "chat.json", {}) or {}
    threads = {k: v for k, v in (ch.get("threads") or {}).items() if key in k.split("|")}
    return notes, threads


def _courses_of_doctor(did):
    out = []
    for c in config.list_courses():
        if did == "master" or (c.get("meta") or {}).get("owner") == did:
            out.append(c["code"])
    return out


def personal_contents(key):
    """What a personal backup of `key` holds: [(title_key, count)] for the page, and the files {arc: bytes or Path}."""
    from core import students, doctors
    d = base() / "data"
    files, summary = {}, []
    notes, threads = _mentions(key)
    if key.startswith("s:"):
        code = key[2:]
        acc = students.get(code) or {"code": code}
        files["account.json"] = json.dumps(acc, ensure_ascii=False, indent=1)
        rows = _log_rows(lambda sh, r: str(r.get("student_code", "")) == code)
        for sh, rr in rows.items():
            files[f"activity/{sh}.csv"] = _csv(rr)
        summary.append(("bk_i_activity", sum(len(v) for v in rows.values())))
        saved = (_json(d / "bookmarks.json", {}) or {}).get(code, [])
        files["saved_questions.json"] = json.dumps(saved, ensure_ascii=False, indent=1)
        summary.append(("bk_i_saved", len(saved)))
        n_att = 0
        for cdir in sorted(d.glob("*/exams/attempts")):
            for f in cdir.glob("*.json"):
                a = _json(f, {}) or {}
                if a.get("student") == code:
                    files[f"exams/{cdir.parent.parent.name}/{f.name}"] = f
                    n_att += 1
        summary.append(("bk_i_exams", n_att))
        dates = (_json(d / "exam_dates.json", {}) or {}).get(code, {})
        files["exam_dates.json"] = json.dumps(dates, ensure_ascii=False, indent=1)
        mf = d / "myfiles" / code
        n_mf = 0
        if mf.exists():
            for meta in mf.glob("*/meta.json"):
                files[f"my_files/{meta.parent.name}/meta.json"] = meta
                n_mf += len((_json(meta, {}) or {}).get("files", []))
        summary.append(("bk_i_myfiles", n_mf))
    else:
        did = key[2:]
        doc = dict(doctors.get(did) or {"id": did})
        for k in list(doc):
            if "pw" in k.lower() or "hash" in k.lower() or "password" in k.lower() or k in ("initial", "new"):
                doc.pop(k, None)
        files["account.json"] = json.dumps(doc, ensure_ascii=False, indent=1)
        courses = _courses_of_doctor(did) if doc.get("role", "doctor") != "admin" else []
        n_bank = n_att = 0
        for code in courses:
            cd = d / code
            for f in (cd / "exams").rglob("*.json") if (cd / "exams").exists() else []:
                files[f"courses/{code}/exams/{f.relative_to(cd / 'exams').as_posix()}"] = f
                if f.name == "bank.json":
                    n_bank += len((_json(f, {}) or {}).get("questions", {}))
                else:
                    n_att += 1
            if (cd / "course.json").exists():
                files[f"courses/{code}/course.json"] = cd / "course.json"
        cset = set(courses)
        rows = _log_rows(lambda sh, r: str(r.get("course", "")) in cset) if cset else {}
        for sh, rr in rows.items():
            files[f"activity/{sh}.csv"] = _csv(rr)
        anns = [a for a in (_json(d / "announcements.json", []) or []) if a.get("by") == did]
        files["announcements.json"] = json.dumps(anns, ensure_ascii=False, indent=1)
        summary += [("bk_i_courses", len(courses)), ("bk_i_bank", n_bank), ("bk_i_attempts", n_att),
                    ("bk_i_activity", sum(len(v) for v in rows.values())), ("bk_i_ann", len(anns))]
    files["notifications.json"] = json.dumps(notes, ensure_ascii=False, indent=1)
    files["chats.json"] = json.dumps(threads, ensure_ascii=False, indent=1)
    summary += [("bk_i_notifs", len(notes)), ("bk_i_chats", len(threads))]
    from core import assistant
    hist = assistant._hist_file(key)
    msgs = _json(hist, []) if hist.exists() else []
    if hist.exists():
        files["rafiq_conversation.json"] = hist
    summary.append(("bk_i_rafiq", len(msgs) if isinstance(msgs, list) else 0))
    return summary, files


def _write_zip(target, files, extra=None):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, v in files.items():
            if isinstance(v, Path):
                try:
                    z.write(v, arc)
                except OSError:
                    pass
            else:
                z.writestr(arc, v)
        for arc, real in (extra or []):
            try:
                z.write(real, arc)
            except OSError:
                pass


def make_personal(key):
    """Store today's personal copy of `key` (the last KEEP_USER are kept). Returns its info."""
    folder = root() / "users" / safe(key)
    folder.mkdir(parents=True, exist_ok=True)
    now = _now()
    name = f"me_{now:%Y-%m-%d_%H%M%S}.zip"
    while (folder / name).exists():
        from datetime import timedelta
        now += timedelta(seconds=1)
        name = f"me_{now:%Y-%m-%d_%H%M%S}.zip"
    _, files = personal_contents(key)
    files["BACKUP.json"] = json.dumps({"made": now.isoformat(timespec="minutes"), "who": key}, indent=1)
    tmp = folder / (name + ".part")
    _write_zip(tmp, files)
    tmp.replace(folder / name)
    _prune(folder, "me_*.zip", KEEP_USER)
    return {"name": name, "size": (folder / name).stat().st_size}


def list_personal(key):
    return _list(root() / "users" / safe(key), "me_*.zip")


def personal_path(key, name):
    if not re.fullmatch(r"me_[\d_-]+\.zip", name or ""):
        return None
    p = root() / "users" / safe(key) / name
    return p if p.exists() else None


def full_personal(key):
    """A full personal copy in memory, with the files the person uploaded (My files) — for the download button."""
    _, files = personal_contents(key)
    extra = []
    if key.startswith("s:"):
        mf = base() / "data" / "myfiles" / key[2:]
        if mf.exists():
            extra = [("my_files/" + f.relative_to(mf).as_posix(), f) for f in mf.rglob("*") if f.is_file() and f.name != "meta.json"]
    files["BACKUP.json"] = json.dumps({"made": _now().isoformat(timespec="minutes"), "who": key, "full": True}, indent=1)
    buf = io.BytesIO()
    _write_zip(buf, files, extra)
    buf.seek(0)
    return buf


def forget(key):
    shutil.rmtree(root() / "users" / safe(key), ignore_errors=True)


# ------------------------------------------------------------------ automatic copies (each person picks how often)
FREQS = ("never", "daily", "weekly", "monthly", "yearly")
_DAYS = {"daily": 1, "weekly": 7, "monthly": 30, "yearly": 365}
SITE_KEY = "d:master"                                            # the main admin's choice also rules the site copy


def _pfile():
    return base() / "data" / "backup_prefs.json"


def get_freq(key):
    try:
        f = (json.loads(_pfile().read_text(encoding="utf-8")) or {}).get(key)
    except Exception:                                            # noqa: BLE001
        f = None
    return f if f in FREQS else "daily"


def set_freq(key, freq):
    if not key or freq not in FREQS:
        return False
    with _LOCK:
        try:
            d = json.loads(_pfile().read_text(encoding="utf-8")) or {}
        except Exception:                                        # noqa: BLE001
            d = {}
        d[key] = freq
        _pfile().parent.mkdir(parents=True, exist_ok=True)
        _pfile().write_text(json.dumps(d, indent=1), encoding="utf-8")
    return True


def _due(items, freq, now):
    """True when the newest copy is older than the chosen interval (or there is none)."""
    if freq not in _DAYS:
        return False
    if not items:
        return True
    try:
        last = datetime.strptime(items[0]["when"], "%Y-%m-%d %H:%M")
    except Exception:                                            # noqa: BLE001
        return True
    return (now - last).total_seconds() >= _DAYS[freq] * 86400 - 3600 * 2 if freq != "daily" else last.date() < now.date()


def delete_all_personal(key):
    n = len(list_personal(key))
    forget(key)
    return n


def delete_all_site():
    n = 0
    for b in list_site():
        if delete_site(b["name"]):
            n += 1
    return n


def daily(key=None):
    """Called on every request. The first call of the day checks the site copy and the first visit of the day of a signed-in person
    checks his personal copy; a copy is made only when it is due under the frequency that person chose (never / daily / weekly /
    monthly / yearly). Runs in a background thread, never slowing the page."""
    now = _now()
    day = now.date().isoformat()
    todo = []
    if ("site", day) not in _done_today:
        _done_today.add(("site", day))
        if _due(list_site(), get_freq(SITE_KEY), now):
            todo.append(lambda: make_site("auto"))
    if key and (key, day) not in _done_today:
        _done_today.add((key, day))
        if _due(list_personal(key), get_freq(key), now):
            todo.append(lambda: make_personal(key))
    if todo:
        def run():
            for f in todo:
                try:
                    f()
                except Exception:                                # noqa: BLE001
                    pass
        threading.Thread(target=run, daemon=True).start()
    return len(todo)
