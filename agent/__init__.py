"""Rafiq layer 2: an LLM agent that plans, calls Masar's own functions as tools, observes the results and answers.

agent/providers.py  the AI providers the main admin can choose from (any OpenAI-compatible service + Anthropic)
agent/settings.py   chosen provider/model, on/off switch, limits and prices (data/llm_settings.json);
                    API keys only in secrets/llm_keys.json (git-ignored, outside the site backups) or environment variables
agent/llm.py        one HTTP client for every provider (function calling), usage recorded per call
agent/usage.py      the usage dashboard numbers (tokens, time, cost, remaining budget)
agent/tools.py      wrappers around existing Masar functions, permission-checked
agent/agents.py     Tutor / Planner / Monitor: system prompts and tool lists
agent/guard.py      slide-source rule, "Not found", privacy refusal, low image confidence
agent/memory.py     per-user goal, plan, quiz and pending suggestions between messages
agent/trace.py      every step logged (agent, tool, arguments, result summary, time)
agent/loop.py       plan -> call tool -> observe -> re-plan, at most 6 steps
If the AI service is off, not set up, over its limit or failing, Rafiq answers with layer 1 (the intent router)."""
