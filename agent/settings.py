"""Settings of the AI layer, chosen by the main admin on the "AI models" page.

data/llm_settings.json  (git-ignored, in the site backup): active provider + model, on/off, daily limit per user,
                        monthly token budget, prices per million tokens, verification results, last rate-limit headers.
secrets/llm_keys.json   (git-ignored, NOT in the site backup, file mode 600): the API keys, one per provider.
An environment variable RAFIQ_KEY_<PROVIDER> (e.g. RAFIQ_KEY_GEMINI) wins over the saved key, so a key can also live
only in the WSGI file. Keys are never sent back to the browser: the page shows only the last 4 characters."""
import json
import os
import threading

import config
from agent import providers

_LOCK = threading.Lock()

DEFAULTS = {
    "enabled": False,          # main switch: Rafiq layer 2 on / off
    "provider": "",            # active provider id
    "model": "",               # active model name
    "daily_limit": 40,         # agent messages per user per day
    "monthly_budget": 1000000, # tokens per month the admin allows (0 = no budget)
    "max_steps": 6,
    "failover": True,          # if the active provider fails (expired key, limit, outage) try the other verified providers automatically
    "timeout": 30,
    "temperature": 0.2,
    "providers": {},           # pid -> {"model", "base", "price_in", "price_out", "verified", "verified_at", "status", "models": [...]}
    "limits": {},              # pid -> rate-limit headers seen on the last call {"remaining_tokens", "remaining_requests", "reset", "at"}
}


def _settings_file():
    return config.BASE_DIR / "data" / "llm_settings.json"


def _keys_file():
    return config.BASE_DIR / "secrets" / "llm_keys.json"


def load():
    try:
        d = json.loads(_settings_file().read_text(encoding="utf-8"))
    except Exception:                                   # noqa: BLE001 - missing or broken file: defaults
        d = {}
    out = json.loads(json.dumps(DEFAULTS))
    out.update({k: v for k, v in d.items() if k in DEFAULTS})
    return out


def save(d):
    with _LOCK:
        f = _settings_file()
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps({k: d.get(k, DEFAULTS[k]) for k in DEFAULTS}, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(f)


def update(**kw):
    d = load()
    d.update({k: v for k, v in kw.items() if k in DEFAULTS})
    save(d)
    return d


def provider_cfg(pid, d=None):
    """Settings of one provider, filled with the catalogue defaults."""
    d = d or load()
    p = providers.get(pid) or {}
    c = dict(d["providers"].get(pid) or {})
    c.setdefault("model", (p.get("models") or [""])[0])
    c.setdefault("base", p.get("base", ""))
    c.setdefault("price_in", 0.0)
    c.setdefault("price_out", 0.0)
    c.setdefault("verified", False)
    c.setdefault("status", "")
    c.setdefault("verified_at", "")
    c.setdefault("models", [])
    return c


def set_provider(pid, **kw):
    d = load()
    c = provider_cfg(pid, d)
    c.update(kw)
    d["providers"][pid] = c
    save(d)
    return c


def reset_provider(pid):
    """Forget everything saved for one provider (model, status, model list, limits). Its past usage rows stay in the log."""
    d = load()
    d["providers"].pop(pid, None)
    d.get("limits", {}).pop(pid, None)
    save(d)


# ------------------------------------------------------------------ keys
def _read_keys():
    try:
        return json.loads(_keys_file().read_text(encoding="utf-8"))
    except Exception:                                   # noqa: BLE001
        return {}


def get_key(pid):
    env = os.environ.get("RAFIQ_KEY_" + pid.upper())
    if env:
        return env.strip()
    return (_read_keys().get(pid) or "").strip()


def key_source(pid):
    if os.environ.get("RAFIQ_KEY_" + pid.upper()):
        return "env"
    return "file" if _read_keys().get(pid) else ""


def set_key(pid, key):
    with _LOCK:
        keys = _read_keys()
        if key:
            keys[pid] = key.strip()
        else:
            keys.pop(pid, None)
        f = _keys_file()
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(keys), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        tmp.replace(f)


def masked(pid):
    k = get_key(pid)
    return ("•••• " + k[-4:]) if len(k) >= 8 else ("••••" if k else "")


def ready(d=None):
    """True when layer 2 may run: switched on, a provider chosen, verified, and a key (or a key-less local server)."""
    d = d or load()
    pid = d.get("provider")
    p = providers.get(pid)
    if not d.get("enabled"):
        return False
    if not p:
        return False
    c = provider_cfg(pid, d)
    if bool(c.get("verified")) and bool(get_key(pid) or p.get("nokey")):
        return True
    return bool(d.get("failover", True)) and any_backup(d)          # the active one is down: a backup can still answer


def any_backup(d=None):
    """Another verified provider with a key, for failover."""
    d = d or load()
    return any(q["id"] != d.get("provider") and provider_cfg(q["id"], d).get("verified") and (get_key(q["id"]) or q.get("nokey")) for q in providers.PROVIDERS)
