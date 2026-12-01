"""One client for every AI provider: OpenAI-compatible chat completions (Gemini, Groq, DeepSeek, OpenRouter, Mistral, xAI,
OpenAI, Together, Cerebras, NVIDIA, Hugging Face, Ollama, …) and Anthropic Messages (Claude).

Standard library only (urllib), so nothing new to install on the host; the host's outgoing proxy (http_proxy /
https_proxy) is used automatically. Every call is recorded in the LLMCalls table (tokens, time, cost, error) for the
usage dashboard; the key itself is never logged.

chat() returns {"ok", "text", "tool_calls": [{"id", "name", "args"}], "usage": {"in", "out"}, "latency_ms", "error", "code"}.
ok=False means the caller must fall back to layer 1."""
import json
import socket
import time
import urllib.error
import urllib.request

from agent import providers, settings

UA = "Masar-Rafiq/2.0"


class LLMError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


# ------------------------------------------------------------------ HTTP
def _http(method, url, headers, body=None, timeout=30):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": UA, **headers,
                                                                          **({"Content-Type": "application/json"} if data else {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            return r.status, dict(r.headers), (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        try:
            detail = e.read().decode("utf-8", "replace")[:400]
        except Exception:                                    # noqa: BLE001
            detail = ""
        code = {400: "bad_request", 401: "bad_key", 403: "forbidden", 404: "not_found", 429: "rate_limit"}.get(e.code,
                                                                                                         "server" if e.code >= 500 else "http")
        raise LLMError(code, f"HTTP {e.code}: {_short(detail)}")
    except urllib.error.URLError as e:
        reason = str(getattr(e, "reason", e))
        if "Tunnel connection failed" in reason or "403" in reason:
            raise LLMError("blocked", "The hosting server blocked this address (free-plan allow-list): " + reason)
        if isinstance(getattr(e, "reason", None), socket.timeout) or "timed out" in reason:
            raise LLMError("timeout", "No answer before the time limit")
        raise LLMError("network", reason[:200])
    except (socket.timeout, TimeoutError):
        raise LLMError("timeout", "No answer before the time limit")
    except json.JSONDecodeError:
        raise LLMError("bad_reply", "The provider did not answer with JSON")


def _short(detail):
    try:
        j = json.loads(detail)
        e = j.get("error", j)
        if isinstance(e, dict):
            return str(e.get("message") or e)[:240]
        return str(e)[:240]
    except Exception:                                        # noqa: BLE001
        return detail[:240]


def _target(pid, key=None, base=None, model=None):
    p = providers.get(pid)
    if not p:
        raise LLMError("no_provider", "Unknown provider")
    c = settings.provider_cfg(pid)
    base = (base or c.get("base") or p.get("base") or "").rstrip("/")
    if not base:
        raise LLMError("no_base", "This provider needs an address (base URL)")
    key = key if key is not None else settings.get_key(pid)
    if not key and not p.get("nokey"):
        raise LLMError("no_key", "No API key saved for this provider")
    return p, base, key, (model or c.get("model") or "")


def _headers(p, key):
    if p["kind"] == "anthropic":
        return {"x-api-key": key, "anthropic-version": "2023-06-01"}
    h = {"Authorization": "Bearer " + key} if key else {}
    if p["id"] == "openrouter":
        h.update({"HTTP-Referer": "https://ahmedhallawa.pythonanywhere.com", "X-Title": "Masar"})
    return h


# ------------------------------------------------------------------ format adapters
def _to_anthropic(messages, tools):
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    out = []
    for m in messages:
        if m["role"] == "system":
            continue
        if m["role"] == "tool":
            block = {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
            if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                out[-1]["content"].append(block)
            else:
                out.append({"role": "user", "content": [block]})
        elif m["role"] == "assistant" and m.get("tool_calls"):
            content = ([{"type": "text", "text": m["content"]}] if m.get("content") else []) + [
                {"type": "tool_use", "id": tc["id"], "name": tc["name"], "input": tc["args"]} for tc in m["tool_calls"]]
            out.append({"role": "assistant", "content": content})
        else:
            out.append({"role": m["role"], "content": m.get("content") or ""})
    body = {"system": system, "messages": out}
    if tools:
        body["tools"] = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]} for t in tools]
    return body


def _to_openai(messages, tools):
    out = []
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            out.append({"role": "assistant", "content": m.get("content") or None,
                        "tool_calls": [{"id": tc["id"], "type": "function",
                                        "function": {"name": tc["name"], "arguments": json.dumps(tc["args"], ensure_ascii=False)}}
                                       for tc in m["tool_calls"]]})
        elif m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m.get("content") or ""})
    body = {"messages": out}
    if tools:
        body["tools"] = [{"type": "function", "function": t} for t in tools]
        body["tool_choice"] = "auto"
    return body


def _parse(p, j):
    if p["kind"] == "anthropic":
        text = "".join(b.get("text", "") for b in j.get("content", []) if b.get("type") == "text")
        calls = [{"id": b["id"], "name": b["name"], "args": b.get("input") or {}} for b in j.get("content", []) if b.get("type") == "tool_use"]
        u = j.get("usage") or {}
        return text, calls, int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
    ch = (j.get("choices") or [{}])[0].get("message") or {}
    calls = []
    for tc in ch.get("tool_calls") or []:
        fn = tc.get("function") or {}
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except json.JSONDecodeError:
            args = {}
        calls.append({"id": tc.get("id") or ("call_%d" % len(calls)), "name": fn.get("name", ""), "args": args if isinstance(args, dict) else {}})
    u = j.get("usage") or {}
    return ch.get("content") or "", calls, int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)


def _limits(pid, headers):
    """Rate-limit headers (Groq, OpenAI, Anthropic, OpenRouter …): what the provider says is left."""
    h = {k.lower(): v for k, v in (headers or {}).items()}
    pick = lambda *names: next((h[n] for n in names if n in h), None)
    lim = {"remaining_tokens": pick("x-ratelimit-remaining-tokens", "anthropic-ratelimit-tokens-remaining",
                                    "anthropic-ratelimit-input-tokens-remaining"),
           "limit_tokens": pick("x-ratelimit-limit-tokens", "anthropic-ratelimit-tokens-limit"),
           "remaining_requests": pick("x-ratelimit-remaining-requests", "anthropic-ratelimit-requests-remaining"),
           "limit_requests": pick("x-ratelimit-limit-requests", "anthropic-ratelimit-requests-limit"),
           "reset": pick("x-ratelimit-reset-tokens", "x-ratelimit-reset-requests", "anthropic-ratelimit-tokens-reset")}
    if any(lim.values()):
        lim["at"] = time.strftime("%Y-%m-%d %H:%M")
        d = settings.load()
        d["limits"][pid] = lim
        settings.save(d)


# ------------------------------------------------------------------ public
def chat(messages, tools=None, pid=None, model=None, key=None, base=None, user="", kind="agent", max_tokens=900, timeout=None):
    """One model call. With no provider named (live traffic) and failover on, a failed call is retried on the other VERIFIED providers that
    have a key (expired key, rate limit, outage), so a dead key does not switch Rafiq's layer 2 off. The reply says which provider answered."""
    r = _chat_once(messages, tools, pid, model, key, base, user, kind, max_tokens, timeout)
    d = settings.load()
    if r["ok"] or pid or key or not d.get("failover", True):
        return r
    first = d.get("provider")
    for p in providers.PROVIDERS:
        c = settings.provider_cfg(p["id"], d)
        if p["id"] == first or not c.get("verified") or not (settings.get_key(p["id"]) or p.get("nokey")):
            continue
        r2 = _chat_once(messages, tools, p["id"], c.get("model") or None, None, None, user, kind, max_tokens, timeout)
        if r2["ok"]:
            r2["failover"] = p["id"]
            return r2
    return r


def _chat_once(messages, tools=None, pid=None, model=None, key=None, base=None, user="", kind="agent", max_tokens=900, timeout=None):
    d = settings.load()
    pid = pid or d.get("provider")
    t0 = time.time()
    res = {"ok": False, "text": "", "tool_calls": [], "usage": {"in": 0, "out": 0}, "latency_ms": 0, "error": "", "code": ""}
    try:
        p, b, k, m = _target(pid, key, base, model)
        if not m:
            raise LLMError("no_model", "Choose a model first")
        if p["kind"] == "anthropic":
            body = {"model": m, "max_tokens": max_tokens, "temperature": d["temperature"], **_to_anthropic(messages, tools)}
            url = b + "/messages"
        else:
            body = {"model": m, "max_tokens": max_tokens, "temperature": d["temperature"], **_to_openai(messages, tools)}
            url = b + "/chat/completions"
        status, headers, j = _http("POST", url, _headers(p, k), body, timeout or d["timeout"])
        text, calls, tin, tout = _parse(p, j)
        _limits(pid, headers)
        res.update(ok=True, text=(text or "").strip(), tool_calls=calls, usage={"in": tin, "out": tout})
    except LLMError as e:
        res.update(error=e.message, code=e.code)
    except Exception as e:                                    # noqa: BLE001 - never break the site
        res.update(error=f"{type(e).__name__}: {e}"[:240], code="crash")
    res["latency_ms"] = int((time.time() - t0) * 1000)
    from agent import usage
    usage.record(user=user, provider=pid or "", model=model or settings.provider_cfg(pid or "").get("model", ""), kind=kind,
                 tokens_in=res["usage"]["in"], tokens_out=res["usage"]["out"], latency_ms=res["latency_ms"],
                 ok=res["ok"], error=(res["code"] + ": " + res["error"]) if res["error"] else "")
    return res


def list_models(pid, key=None, base=None):
    """The provider's own current model list (GET {base}/models). [] when the provider has no list."""
    p, b, k, _ = _target(pid, key, base, "x")
    _, _, j = _http("GET", b + "/models", _headers(p, k), timeout=20)
    rows = j.get("data") if isinstance(j, dict) else j
    ids = []
    for r in rows or []:
        mid = r.get("id") if isinstance(r, dict) else str(r)
        if mid:
            ids.append(mid.split("models/", 1)[-1] if pid == "gemini" else mid)
    return sorted(set(ids))


def verify(pid, key=None, model=None, base=None, user="admin"):
    """Check a key: read the model list (when the provider has one) and make one tiny call.
    Returns {"ok", "code", "message", "models", "latency_ms", "reply"}."""
    out = {"ok": False, "code": "", "message": "", "models": [], "latency_ms": 0, "reply": ""}
    try:
        out["models"] = list_models(pid, key, base)
    except LLMError as e:
        if e.code in ("bad_key", "blocked", "network", "timeout", "no_key", "no_base", "no_provider"):
            out.update(code=e.code, message=e.message)
            return out
    except Exception:                                         # noqa: BLE001 - a missing list is not fatal
        pass
    if not model and out["models"]:
        model = out["models"][0]
    r = chat([{"role": "user", "content": "Reply with the single word OK."}], pid=pid, model=model, key=key, base=base,
             user=user, kind="verify", max_tokens=16, timeout=25)
    out.update(ok=r["ok"], code=r["code"] or "ok", message=r["error"] or "Confirmed", latency_ms=r["latency_ms"], reply=r["text"][:60])
    out["model"] = model
    return out


def balance(pid):
    """Credit left, for the providers that publish it (OpenRouter, DeepSeek). None when unknown."""
    try:
        k = settings.get_key(pid)
        if not k:
            return None
        if pid == "openrouter":
            _, _, j = _http("GET", "https://openrouter.ai/api/v1/key", {"Authorization": "Bearer " + k}, timeout=15)
            dd = j.get("data") or {}
            lim = dd.get("limit")
            return {"used_usd": dd.get("usage"), "limit_usd": lim, "left_usd": (lim - (dd.get("usage") or 0)) if lim else None,
                    "free_tier": dd.get("is_free_tier")}
        if pid == "deepseek":
            _, _, j = _http("GET", "https://api.deepseek.com/user/balance", {"Authorization": "Bearer " + k}, timeout=15)
            b = (j.get("balance_infos") or [{}])[0]
            return {"left": b.get("total_balance"), "currency": b.get("currency")}
    except Exception:                                         # noqa: BLE001
        return None
    return None
