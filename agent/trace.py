"""Every agent step goes to the AgentSteps table: who, which agent, step number, tool, arguments, a short result, time.
Step 0 is the user's message itself (the daily limit counts those). The main admin reads them on the AI models page."""
import json
import secrets

from core.logger import log_to_excel, read_sheet


def new_turn():
    return secrets.token_hex(4)


def step(user, turn, agent, n, tool, args, result, ms, course=""):
    try:
        log_to_excel("AgentSteps", {"user": user, "turn": turn, "agent": agent, "step": n, "tool": tool,
                                    "args": json.dumps(args, ensure_ascii=False)[:500] if not isinstance(args, str) else args[:500],
                                    "result": (result if isinstance(result, str) else json.dumps(result, ensure_ascii=False))[:500],
                                    "latency_ms": int(ms), "course": course})
    except Exception as e:                               # noqa: BLE001 - a trace must never break an answer
        print("agent trace:", e)


def recent(n=40):
    return read_sheet("AgentSteps")[-n:][::-1]
