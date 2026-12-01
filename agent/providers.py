"""The AI providers the main admin can pick on the "AI models" page.

Almost every provider today speaks the OpenAI chat-completions format (POST {base}/chat/completions, GET {base}/models),
so one client covers them all; Anthropic (Claude) has its own Messages format and gets its own adapter.
OpenRouter alone gives access to hundreds of models from every company with one key, and "custom" accepts any other
OpenAI-compatible address (a university server, Ollama on a laptop, a new company).
The model names below are only suggestions: the page reads the real, current list from the provider with the key."""

PROVIDERS = [
    # id, name, kind, base URL, where to get a key, suggested models (the live list replaces them), note
    {"id": "gemini", "name": "Google Gemini", "kind": "openai", "base": "https://generativelanguage.googleapis.com/v1beta/openai",
     "keys": "https://aistudio.google.com/apikey", "models": ["gemini-2.5-flash"], "free": True},
    {"id": "groq", "name": "Groq (Llama, Qwen, Mixtral…)", "kind": "openai", "base": "https://api.groq.com/openai/v1",
     "keys": "https://console.groq.com/keys", "models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"], "free": True},
    {"id": "openrouter", "name": "OpenRouter (hundreds of models)", "kind": "openai", "base": "https://openrouter.ai/api/v1",
     "keys": "https://openrouter.ai/keys", "models": ["meta-llama/llama-3.3-70b-instruct:free", "deepseek/deepseek-chat"], "free": True},
    {"id": "anthropic", "name": "Anthropic Claude", "kind": "anthropic", "base": "https://api.anthropic.com/v1",
     "keys": "https://console.anthropic.com/settings/keys", "models": ["claude-3-5-haiku-latest", "claude-3-5-sonnet-latest"]},
    {"id": "openai", "name": "OpenAI (GPT)", "kind": "openai", "base": "https://api.openai.com/v1",
     "keys": "https://platform.openai.com/api-keys", "models": ["gpt-4o-mini", "gpt-4o"]},
    {"id": "deepseek", "name": "DeepSeek", "kind": "openai", "base": "https://api.deepseek.com/v1",
     "keys": "https://platform.deepseek.com/api_keys", "models": ["deepseek-chat", "deepseek-reasoner"]},
    {"id": "mistral", "name": "Mistral AI", "kind": "openai", "base": "https://api.mistral.ai/v1",
     "keys": "https://console.mistral.ai/api-keys", "models": ["mistral-small-latest", "mistral-large-latest"], "free": True},
    {"id": "xai", "name": "xAI Grok", "kind": "openai", "base": "https://api.x.ai/v1",
     "keys": "https://console.x.ai", "models": ["grok-2-latest"]},
    {"id": "cerebras", "name": "Cerebras", "kind": "openai", "base": "https://api.cerebras.ai/v1",
     "keys": "https://cloud.cerebras.ai", "models": ["llama-3.3-70b"], "free": True},
    {"id": "together", "name": "Together AI", "kind": "openai", "base": "https://api.together.xyz/v1",
     "keys": "https://api.together.ai/settings/api-keys", "models": ["meta-llama/Llama-3.3-70B-Instruct-Turbo"]},
    {"id": "fireworks", "name": "Fireworks AI", "kind": "openai", "base": "https://api.fireworks.ai/inference/v1",
     "keys": "https://fireworks.ai/account/api-keys", "models": ["accounts/fireworks/models/llama-v3p3-70b-instruct"]},
    {"id": "sambanova", "name": "SambaNova", "kind": "openai", "base": "https://api.sambanova.ai/v1",
     "keys": "https://cloud.sambanova.ai/apis", "models": ["Meta-Llama-3.3-70B-Instruct"], "free": True},
    {"id": "nvidia", "name": "NVIDIA NIM", "kind": "openai", "base": "https://integrate.api.nvidia.com/v1",
     "keys": "https://build.nvidia.com", "models": ["meta/llama-3.3-70b-instruct"], "free": True},
    {"id": "huggingface", "name": "Hugging Face", "kind": "openai", "base": "https://router.huggingface.co/v1",
     "keys": "https://huggingface.co/settings/tokens", "models": ["meta-llama/Llama-3.3-70B-Instruct"], "free": True},
    {"id": "github", "name": "GitHub Models", "kind": "openai", "base": "https://models.github.ai/inference",
     "keys": "https://github.com/settings/tokens", "models": ["openai/gpt-4o-mini"], "free": True},
    {"id": "cohere", "name": "Cohere", "kind": "openai", "base": "https://api.cohere.ai/compatibility/v1",
     "keys": "https://dashboard.cohere.com/api-keys", "models": ["command-r-plus"], "free": True},
    {"id": "qwen", "name": "Alibaba Qwen", "kind": "openai", "base": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
     "keys": "https://modelstudio.console.alibabacloud.com", "models": ["qwen-plus", "qwen-turbo"]},
    {"id": "moonshot", "name": "Moonshot Kimi", "kind": "openai", "base": "https://api.moonshot.ai/v1",
     "keys": "https://platform.moonshot.ai", "models": ["moonshot-v1-8k"]},
    {"id": "zhipu", "name": "Zhipu GLM", "kind": "openai", "base": "https://api.z.ai/api/paas/v4",
     "keys": "https://z.ai", "models": ["glm-4-flash"], "free": True},
    {"id": "ollama", "name": "Ollama (own computer / server)", "kind": "openai", "base": "http://localhost:11434/v1",
     "keys": "https://ollama.com", "models": ["llama3.1"], "nokey": True},
    {"id": "custom", "name": "Other (any OpenAI-compatible address)", "kind": "openai", "base": "",
     "keys": "", "models": [], "custom": True},
]

# More providers (all OpenAI-compatible) and a wider list of well-known model names per provider.
# These are only suggestions to pick from: "Refresh the list" on the page reads the provider's real, current list with the key,
# and "Add a model" accepts any name the provider offers.
PROVIDERS[-1:-1] = [
    {"id": "perplexity", "name": "Perplexity (Sonar, with web search)", "kind": "openai", "base": "https://api.perplexity.ai",
     "keys": "https://www.perplexity.ai/settings/api", "models": ["sonar", "sonar-pro", "sonar-reasoning"]},
    {"id": "deepinfra", "name": "DeepInfra", "kind": "openai", "base": "https://api.deepinfra.com/v1/openai",
     "keys": "https://deepinfra.com/dash/api_keys", "models": ["meta-llama/Llama-3.3-70B-Instruct", "Qwen/Qwen2.5-72B-Instruct"]},
    {"id": "hyperbolic", "name": "Hyperbolic", "kind": "openai", "base": "https://api.hyperbolic.xyz/v1",
     "keys": "https://app.hyperbolic.xyz/settings", "models": ["meta-llama/Llama-3.3-70B-Instruct"]},
    {"id": "lmstudio", "name": "LM Studio (own computer)", "kind": "openai", "base": "http://localhost:1234/v1",
     "keys": "https://lmstudio.ai", "models": [], "nokey": True},
]

_MORE = {
    "gemini": ["gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-3.8-flash"],
    "groq": ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3-32b", "moonshotai/kimi-k2-instruct"],
    "openrouter": ["openrouter/free", "openrouter/auto", "openai/gpt-4o", "openai/gpt-4o-mini", "anthropic/claude-3.5-sonnet", "google/gemini-2.5-flash",
                   "google/gemini-2.5-pro", "meta-llama/llama-3.3-70b-instruct", "deepseek/deepseek-r1", "qwen/qwen-2.5-72b-instruct",
                   "mistralai/mistral-large", "x-ai/grok-3"],
    "anthropic": ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-sonnet-4-5", "claude-haiku-4-5", "claude-3-7-sonnet-latest"],
    "openai": ["gpt-4.1", "gpt-4.1-mini", "gpt-4.1-nano", "o3-mini", "o4-mini", "gpt-5", "gpt-5-mini"],
    "mistral": ["mistral-medium-latest", "codestral-latest", "open-mistral-nemo", "ministral-8b-latest"],
    "xai": ["grok-3", "grok-3-mini", "grok-4"],
    "cerebras": ["llama3.1-8b", "qwen-3-32b", "gpt-oss-120b"],
    "together": ["meta-llama/Llama-3.1-8B-Instruct-Turbo", "Qwen/Qwen2.5-72B-Instruct-Turbo", "deepseek-ai/DeepSeek-V3"],
    "fireworks": ["accounts/fireworks/models/deepseek-v3", "accounts/fireworks/models/qwen2p5-72b-instruct"],
    "sambanova": ["Meta-Llama-3.1-8B-Instruct", "DeepSeek-V3-0324", "Qwen3-32B"],
    "nvidia": ["meta/llama-3.1-8b-instruct", "nvidia/llama-3.1-nemotron-70b-instruct", "deepseek-ai/deepseek-r1"],
    "huggingface": ["Qwen/Qwen2.5-72B-Instruct", "deepseek-ai/DeepSeek-V3"],
    "github": ["openai/gpt-4o", "openai/gpt-4.1", "meta/Llama-3.3-70B-Instruct", "deepseek/DeepSeek-V3-0324"],
    "cohere": ["command-r", "command-a-03-2025"],
    "qwen": ["qwen-max", "qwen-long", "qwen3-235b-a22b"],
    "moonshot": ["moonshot-v1-32k", "moonshot-v1-128k", "kimi-k2-0905-preview"],
    "zhipu": ["glm-4-plus", "glm-4-air", "glm-4.5"],
    "ollama": ["llama3.1", "llama3.2", "qwen2.5", "mistral", "gemma2", "deepseek-r1"],
}
for _p in PROVIDERS:
    _p["models"] = list(dict.fromkeys(list(_p.get("models") or []) + _MORE.get(_p["id"], [])))

BY_ID = {p["id"]: p for p in PROVIDERS}


def get(pid):
    return BY_ID.get(pid)
