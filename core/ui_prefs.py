"""Per-person layout choices: which header tabs, header tools and home-page shortcuts are shown, and in what order.

Stored server-side in data/ui_prefs.json (keyed by the person's key 's:<code>' / 'd:<id>') so the layout follows the person to any device.
The catalogue below says what each kind of user can customise; 'locked' items (Home) can never be hidden.
Permissions are NOT decided here: a shortcut the person has no permission for is never shown, whatever they choose."""
import json
import threading

import config

_LOCK = threading.Lock()

# kind -> role -> [(id, i18n label key, locked)]
CATALOG = {
    "nav": {
        "staff": [("home", "nav_home", True), ("dash", "nav_dashboard", False), ("content", "nav_content", False),
                  ("search", "qs_title", False), ("chat", "nav_chat", False), ("help", "nav_help", False)],
        "student": [("home", "nav_home", True), ("ask", "nav_ask", False), ("studio", "nav_studio", False), ("courses", "cd_nav", False),
                    ("badges", "nav_badges", False), ("chat", "nav_chat", False), ("help", "nav_help", False)],
    },
    "tools": {
        "staff": [("support", "sup_title", False), ("backup", "bk_title", False)],
        "student": [("support", "sup_title", False), ("search", "qs_title", False), ("backup", "bk_title", False), ("cal", "nav_calendar", False)],
    },
    "chips": {
        "staff": [("ann", "ann_title", False), ("report", "rep_link", False), ("ew", "ew_link", False), ("audit", "aud_link", False),
                  ("rafiq", "rl_link", False), ("ai", "ai_link", False), ("support", "support_inbox", False)],
        "student": [("continue", "home_continue", False), ("ask", "home_ask", False), ("mistakes", "ui_mistakes", False)],
    },
}
KINDS = tuple(CATALOG)


def _file():
    return config.BASE_DIR / "data" / "ui_prefs.json"


def _load():
    try:
        return json.loads(_file().read_text(encoding="utf-8"))
    except Exception:                                                              # noqa: BLE001
        return {}


def role_of(key):
    return "student" if (key or "").startswith("s:") else "staff"


def ids(kind, role):
    return [i for i, _l, _k in CATALOG[kind][role]]


def get(key):
    """{kind: {"order": [...all ids...], "hide": [...]}} — always complete and clean for this person's role."""
    raw = (_load().get(key) or {}) if key else {}
    role, out = role_of(key), {}
    for kind in KINDS:
        known = ids(kind, role)
        locked = {i for i, _l, k in CATALOG[kind][role] if k}
        r = raw.get(kind) or {}
        order = [i for i in (r.get("order") or []) if i in known]
        order += [i for i in known if i not in order]
        out[kind] = {"order": order, "hide": [i for i in (r.get("hide") or []) if i in known and i not in locked]}
    return out


def set_(key, kind, order=None, hide=None):
    if not key or kind not in KINDS:
        return False
    cur = get(key)[kind]
    if order is not None:
        cur["order"] = [str(i) for i in order]
    if hide is not None:
        cur["hide"] = [str(i) for i in hide]
    with _LOCK:
        data = _load()
        data.setdefault(key, {})[kind] = {"order": cur["order"], "hide": cur["hide"]}
        data[key][kind] = get_clean(key, kind, data[key][kind])
        f = _file()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


def get_clean(key, kind, r):
    role = role_of(key)
    known = ids(kind, role)
    locked = {i for i, _l, k in CATALOG[kind][role] if k}
    order = [i for i in r.get("order", []) if i in known]
    order += [i for i in known if i not in order]
    return {"order": order, "hide": [i for i in r.get("hide", []) if i in known and i not in locked]}


def reset(key, kind=None):
    with _LOCK:
        data = _load()
        if key in data:
            if kind:
                data[key].pop(kind, None)
            else:
                data.pop(key, None)
            f = _file()
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


def helpers(key):
    """(on, pos) for templates: on(kind, id) -> shown?, pos(kind, id) -> CSS order number."""
    p = get(key)

    def on(kind, i):
        return i not in p[kind]["hide"]

    def pos(kind, i):
        o = p[kind]["order"]
        return (o.index(i) + 1) * 2 if i in o else 50
    return on, pos
