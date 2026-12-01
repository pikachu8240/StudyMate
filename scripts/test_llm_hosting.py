"""Which AI providers can this server reach? Run it on PythonAnywhere (Bash console):

    cd ~/StudyMate && python3 scripts/test_llm_hosting.py              # reachability of every provider (no key needed)
    python3 scripts/test_llm_hosting.py groq gsk_xxx                   # + one real call with that key
    python3 scripts/test_llm_hosting.py gemini AIza... gemini-2.0-flash

What the results mean
  REACHABLE  the provider answered (401 = "no key" is fine): the free plan lets this address through. Use it.
  BLOCKED    PythonAnywhere's proxy refused the address (free-plan allow-list). Pick another provider, or ask
             PythonAnywhere to add the address (forum "Whitelist request"), or use a paid account (no allow-list).
  TIMEOUT / NETWORK   try again; if it repeats, treat it as blocked.
  With a key:  OK = the key works and Rafiq can use it (put the same key on the AI models page and press Save and verify).
               bad_key = wrong key · rate_limit = free quota used up · not_found = wrong model name.
Nothing is saved by this script; the key is not stored or printed."""
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import providers  # noqa: E402


def probe(p):
    if not p.get("base") or p["base"].startswith("http://localhost"):
        return "SKIP", "local / custom address"
    url = p["base"].rstrip("/") + "/models"
    req = urllib.request.Request(url, headers={"User-Agent": "Masar-hosting-test"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return "REACHABLE", f"HTTP {r.status} in {int((time.time() - t0) * 1000)} ms"
    except urllib.error.HTTPError as e:
        return "REACHABLE", f"HTTP {e.code} (the provider answered) in {int((time.time() - t0) * 1000)} ms"
    except urllib.error.URLError as e:
        reason = str(getattr(e, "reason", e))
        if "Tunnel connection failed" in reason or "403" in reason:
            return "BLOCKED", reason[:120]
        if "timed out" in reason or isinstance(getattr(e, "reason", None), socket.timeout):
            return "TIMEOUT", reason[:120]
        return "NETWORK", reason[:120]
    except (socket.timeout, TimeoutError):
        return "TIMEOUT", "no answer in 15 s"


def main():
    print(f"proxy: {os.environ.get('https_proxy') or os.environ.get('HTTPS_PROXY') or 'none'}\n")
    ok = []
    for p in providers.PROVIDERS:
        status, info = probe(p)
        if status == "REACHABLE":
            ok.append(p["id"])
        print(f"{status:10} {p['id']:12} {p['name'][:34]:34} {info}")
    print("\nReachable from this server:", ", ".join(ok) or "none")
    if len(sys.argv) >= 3:
        pid, key = sys.argv[1], sys.argv[2]
        model = sys.argv[3] if len(sys.argv) > 3 else None
        from agent import llm
        from agent import usage
        usage.record = lambda *a, **k: None                        # this test writes nothing
        print(f"\nReal call to {pid} …")
        v = llm.verify(pid, key=key, model=model)
        print(json.dumps({k: v[k] for k in ("ok", "code", "message", "latency_ms", "reply", "model") if k in v}, ensure_ascii=False, indent=1))
        print(f"models offered: {len(v['models'])}" + (f" (e.g. {', '.join(v['models'][:5])})" if v["models"] else ""))


if __name__ == "__main__":
    main()
