"""Licence check: the site runs only where the owner (Ahmed Hallawa) has put his licence key.

Where the key is read from (first found):
  * the environment variable  MASAR_LICENSE_KEY
  * the file                  secrets/licence.key   (git-ignored)
Only a one-way hash of the key is in the code, so reading the code does not give the key.
Without a valid key every page shows "Unlicensed copy" (see LICENSE). This is a licence notice, not a security wall:
the code is readable, and the LICENSE file is what protects the work.
"""
import hashlib
import hmac
import os

import config

KEY_HASH = "2d981c17486697be55de0fa7bdce23b15adaebd47423bba14208ad84395dcb65"
TRIAL_HASH = "8933ee8ca0caf28488d951c9628727fba276fc575a7c47a63c78bae5060fac21"
TRIAL_LAUNCHES = 3
_ok = {}
_trial = {"counted": False, "ok": False}


def _sha(key):
    return hashlib.sha256(("masar-licence:" + key).encode()).hexdigest()


def trial_expired():
    """True when the trial key is in use and its launches are used up."""
    return _sha(key_text()) == TRIAL_HASH and not _trial_launch_ok()


def _trial_launch_ok():
    """Count this program start once; allowed while the number of starts is at most TRIAL_LAUNCHES."""
    if not _trial["counted"]:
        f = config.BASE_DIR / "secrets" / ".trial_uses"
        try:
            n = int(f.read_text().strip() or 0)
        except (OSError, ValueError):
            n = 0
        n += 1
        try:
            f.parent.mkdir(exist_ok=True)
            f.write_text(str(n))
        except OSError:
            pass
        _trial["counted"] = True
        _trial["ok"] = n <= TRIAL_LAUNCHES
    return _trial["ok"]


def key_text():
    k = os.environ.get("MASAR_LICENSE_KEY", "").strip()
    if not k:
        f = config.BASE_DIR / "secrets" / "licence.key"
        try:
            k = f.read_text(encoding="utf-8").strip()
        except OSError:
            k = ""
    return k


def valid(key=None):
    key = key_text() if key is None else key
    if key not in _ok:
        _ok[key] = bool(key) and hmac.compare_digest(_sha(key), KEY_HASH)
    if _ok[key]:
        return True
    if key and hmac.compare_digest(_sha(key), TRIAL_HASH):
        return _trial_launch_ok()
    return False
