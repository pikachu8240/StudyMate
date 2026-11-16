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
_ok = {}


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
        _ok[key] = bool(key) and hmac.compare_digest(hashlib.sha256(("masar-licence:" + key).encode()).hexdigest(), KEY_HASH)
    return _ok[key]
