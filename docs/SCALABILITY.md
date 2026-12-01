# Masar — scalability plan

**Today:** one Flask app (PythonAnywhere), JSON files + SQLite (`logs.db`), per-course folders, background threads for backups and e-mail.
This is fine for a few hundred students; the plan below says how it grows.

| Stage | Users | Change | Effort |
|---|---|---|---|
| 1 — now | ≤ 500 | single server, JSON + SQLite WAL, daily/weekly backups chosen per person | done |
| 2 | ≤ 5 000 | move accounts / chats / notifications from JSON files to PostgreSQL (the access layer is already isolated per module: `core/students.py`, `notify.py`, `chat.py`, …); run 2+ workers behind a load balancer | 1–2 weeks |
| 3 | ≤ 50 000 | Redis for sessions, rate limits and the agent's short memory; object storage (S3) for uploads and backups; job queue (RQ/Celery) for e-mail, early-warning runs and model calls | 2–3 weeks |
| 4 | many universities | multi-tenant: one course catalogue per faculty, tenant id on every row, per-tenant branding and AI budget | 3–4 weeks |

**Why the design already helps:** content is per course and read-only (slides, banks) so it caches well; the search / classifier models
load once per worker; the agent has step and daily limits plus a monthly token budget; AI calls are logged with cost so spend is visible;
the model is a setting, so cheaper or local models (Ollama) can replace a paid one with no code change.

**Cost control:** layer 1 answers most questions with no external call; layer 2 is used only for multi-step work; per-user daily limit and
monthly budget stop runaway cost.

**Known limits:** JSON writes are file-locked per process (not safe across many workers) — that is the reason for stage 2 first.
