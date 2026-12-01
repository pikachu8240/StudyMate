"""The AI providers the main admin can pick on the "AI models" page.

Almost every provider today speaks the OpenAI chat-completions format (POST {base}/chat/completions, GET {base}/models),
so one client covers them all; Anthropic (Claude) has its own Messages format and gets its own adapter.
OpenRouter alone gives access to hundreds of models from every company with one key, and "custom" accepts any other
OpenAI-compatible address (a university server, Ollama on a laptop, a new company).
The model names below are only suggestions: the page reads the real, current list from the provider with the key."""

PROVIDERS = [
    # id, name, kind, base URL, where to get a key, suggested models (the live list replaces them), note
    {"id": "gemini", "name": "Google Gemini", "kind": "openai", "base": "https://generativelanguage.googleapis.com/v1beta/openai",
     "keys": "https://aistudio.google.com/apikey", "models": ["gemini-2.0-flash", "gemini-1.5-flash"], "free": True},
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

BY_ID = {p["id"]: p for p in PROVIDERS}


def get(pid):
    return BY_ID.get(pid)
