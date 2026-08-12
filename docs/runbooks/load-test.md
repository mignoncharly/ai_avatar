# Load Test Runbook

Targets:

- Auth routes: verify IP rate limits produce `429`.
- Dashboard/history polling: verify stable latency under repeated authenticated requests.
- Upload URL creation: verify backend signed upload URL latency, Supabase upload latency, and rate limiting.
- Job polling: verify Redis and database pool settings under expected concurrency.

Recommended checks:

1. Run against staging only.
2. Use test accounts and short-lived sample data.
3. Monitor database connections, Redis CPU, API latency, and worker queue depth.
4. Stop immediately if provider APIs return sustained `429` or `5xx`.
