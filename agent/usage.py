"""Usage of the AI provider for the "AI models" dashboard: calls, tokens, time, cost, budget left, per day / model / user.

Every call to a provider is one row of the LLMCalls table (agent/llm.py records it). Cost = tokens × the price per
million tokens the admin enters for that provider (0 for a free key, but the page can still show what the same use
would cost at a paid price)."""
import datetime as _d
from collections import defaultdict

from core.logger import log_to_excel, read_sheet
from agent import settings


def price_of(provider, d=None):
    c = settings.provider_cfg(provider, d)
    try:
        return float(c.get("price_in") or 0), float(c.get("price_out") or 0)
    except (TypeError, ValueError):
        return 0.0, 0.0


def record(user, provider, model, kind, tokens_in, tokens_out, latency_ms, ok, error=""):
    try:
        pin, pout = price_of(provider)
        cost = round(tokens_in * pin / 1e6 + tokens_out * pout / 1e6, 6)
        log_to_excel("LLMCalls", {"user": user or "", "provider": provider, "model": model or "", "kind": kind,
                                  "tokens_in": int(tokens_in or 0), "tokens_out": int(tokens_out or 0),
                                  "latency_ms": int(latency_ms or 0), "ok": 1 if ok else 0, "error": (error or "")[:300],
                                  "cost_usd": cost})
    except Exception as e:                                   # noqa: BLE001 - the record must never break an answer
        print("llm usage record:", e)


def rows():
    return read_sheet("LLMCalls")


def today_count(user):
    """Agent messages this user sent today (the daily limit counts agent turns, not each step)."""
    t = _d.date.today().isoformat()
    return sum(1 for r in read_sheet("AgentSteps") if r.get("user") == user and str(r.get("time", "")).startswith(t) and r.get("step") == 0)


def month_tokens(provider=None):
    m = _d.date.today().strftime("%Y-%m")
    return sum(int(r.get("tokens_in") or 0) + int(r.get("tokens_out") or 0) for r in rows()
               if str(r.get("time", "")).startswith(m) and (provider is None or r.get("provider") == provider))


def filtered(days=0, provider=""):
    """Usage rows for the chosen period (0 = everything, ever) and provider ("" = all). Rows are never deleted, so adding or
    removing an API key keeps the whole history."""
    out = rows()
    if provider:
        out = [r for r in out if r.get("provider") == provider]
    if days:
        since = (_d.date.today() - _d.timedelta(days=days - 1)).isoformat()
        out = [r for r in out if str(r.get("time", ""))[:10] >= since]
    return out


def health(provider):
    """What the last real calls say about a provider: ok / quota (key out of credit or rate-limited) / key (wrong or expired) / error."""
    last = [r for r in rows() if r.get("provider") == provider and r.get("kind") in ("agent", "verify", "chat")][-5:]
    if not last:
        return {"state": "", "error": ""}
    r = last[-1]
    if r.get("ok"):
        return {"state": "ok", "error": "", "time": str(r.get("time", ""))[:16]}
    err = str(r.get("error") or "")
    state = "quota" if ("rate_limit" in err or "402" in err or "quota" in err.lower() or "credit" in err.lower()) else ("key" if "bad_key" in err or "forbidden" in err else "error")
    return {"state": state, "error": err[:160], "time": str(r.get("time", ""))[:16]}


def summary(days=14, period=0, provider=""):
    """Everything the dashboard shows. `period` limits the totals to the last N days (0 = all time); `provider` to one provider."""
    d = settings.load()
    all_rows = filtered(period, provider)
    days = max(1, min(period or days, 90)) if period else days
    tot = {"calls": len(all_rows), "ok": 0, "errors": 0, "tokens_in": 0, "tokens_out": 0, "ms": 0, "cost": 0.0,
           "agent": 0, "verify": 0}
    by_day = defaultdict(lambda: {"calls": 0, "tokens": 0, "cost": 0.0})
    by_model = defaultdict(lambda: {"calls": 0, "tokens_in": 0, "tokens_out": 0, "ms": 0, "cost": 0.0, "errors": 0})
    by_user = defaultdict(lambda: {"calls": 0, "tokens": 0})
    errors = defaultdict(int)
    for r in all_rows:
        tin, tout = int(r.get("tokens_in") or 0), int(r.get("tokens_out") or 0)
        ms, cost, ok = int(r.get("latency_ms") or 0), float(r.get("cost_usd") or 0), bool(r.get("ok"))
        tot["tokens_in"] += tin
        tot["tokens_out"] += tout
        tot["ms"] += ms
        tot["cost"] += cost
        tot["ok" if ok else "errors"] += 1
        if r.get("kind") in ("agent", "verify"):
            tot[r["kind"]] += 1
        day = str(r.get("time", ""))[:10]
        by_day[day]["calls"] += 1
        by_day[day]["tokens"] += tin + tout
        by_day[day]["cost"] += cost
        key = (r.get("provider") or "", r.get("model") or "")
        bm = by_model[key]
        bm["calls"] += 1
        bm["tokens_in"] += tin
        bm["tokens_out"] += tout
        bm["ms"] += ms
        bm["cost"] += cost
        bm["errors"] += 0 if ok else 1
        if r.get("user"):
            by_user[r["user"]]["calls"] += 1
            by_user[r["user"]]["tokens"] += tin + tout
        if not ok and r.get("error"):
            errors[str(r["error"]).split(":")[0]] += 1
    today = _d.date.today()
    series = []
    for i in range(days - 1, -1, -1):
        day = (today - _d.timedelta(days=i)).isoformat()
        series.append({"day": day, **by_day.get(day, {"calls": 0, "tokens": 0, "cost": 0.0})})
    used_month = month_tokens()
    budget = int(d.get("monthly_budget") or 0)
    tot["tokens"] = tot["tokens_in"] + tot["tokens_out"]
    tot["avg_ms"] = round(tot["ms"] / tot["calls"]) if tot["calls"] else 0
    tot["success"] = round(100 * tot["ok"] / tot["calls"]) if tot["calls"] else 0
    pin, pout = price_of(d.get("provider"), d)
    return {
        "tot": tot,
        "series": series,
        "max_day": max([s["tokens"] for s in series] + [1]),
        "models": sorted(({"provider": k[0], "model": k[1], **v, "avg_ms": round(v["ms"] / v["calls"]) if v["calls"] else 0}
                          for k, v in by_model.items()), key=lambda x: -x["calls"]),
        "users": sorted(({"user": k, **v} for k, v in by_user.items()), key=lambda x: -x["tokens"])[:10],
        "errors": sorted(errors.items(), key=lambda x: -x[1]),
        "recent": all_rows[-15:][::-1],
        "month_tokens": used_month,
        "budget": budget,
        "budget_left": max(budget - used_month, 0) if budget else None,
        "budget_pct": min(100, round(100 * used_month / budget)) if budget else 0,
        "month_cost": round(sum(float(r.get("cost_usd") or 0) for r in all_rows if str(r.get("time", "")).startswith(today.strftime("%Y-%m"))), 4),
        # what this month's tokens would cost at the active provider's entered price (even when the key is free)
        "paid_estimate": round(sum(int(r.get("tokens_in") or 0) for r in all_rows if str(r.get("time", "")).startswith(today.strftime("%Y-%m"))) * pin / 1e6
                               + sum(int(r.get("tokens_out") or 0) for r in all_rows if str(r.get("time", "")).startswith(today.strftime("%Y-%m"))) * pout / 1e6, 4),
        "limits": d.get("limits", {}),
    }
