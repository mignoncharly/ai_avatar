# Deployment Guide

Phase 8 prepares the app for managed production infrastructure without Docker or Kubernetes.

## Required Environment

- `APP_ENV=production`
- `LOG_FORMAT=json`
- `FRONTEND_URL=https://your-frontend-domain`
- `BACKEND_PUBLIC_URL=https://your-api-domain`
- `CORS_ORIGINS=https://your-frontend-domain`
- `DATABASE_URL` for managed PostgreSQL
- `REDIS_URL` for managed Redis
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`
- `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, `HEYGEN_API_KEY`
- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, Stripe price IDs
- `EMAIL_DELIVERY_ENABLED=true`, `EMAIL_PROVIDER=brevo`, `BREVO_API_KEY`, and a verified `EMAIL_FROM_ADDRESS`
- `JWT_SECRET_KEY` set to a long random value
- `WEBHOOK_SECRET_ENCRYPTION_KEY` set to a separate long random value
- `CSP_REPORT_ONLY=true` during CSP rollout; set to `false` only after reports are clean
- `INTERNAL_API_TOKEN` and `INTERNAL_ALLOWED_CIDRS` for internal/admin endpoints
- `METRICS_ENABLED=false` unless monitoring is configured
- `METRICS_TOKEN` if `/api/v1/metrics` is enabled
- `PUBLIC_API_KEY_RATE_LIMIT_PER_MINUTE`, `PUBLIC_API_USER_RATE_LIMIT_PER_MINUTE`, and `PRO_API_KEY_MONTHLY_QUOTA` set to launch limits

Production secrets must be stored outside the repo, preferably in a managed secret store. For single-server deployments, write them to `/etc/ai-avatar-pipeline/backend.env` with owner-only permissions and load that file through the service manager.

## Release Check

Run before deploying:

```powershell
scripts\release-check.ps1
```

or:

```bash
scripts/release-check.sh
```

The release check includes `scripts/secret-scan.py`, `pip-audit`, `npm audit`, backend tests, frontend lint/typecheck/test/build, migration validation, and the mocked staging smoke test.

## Production Deploy

For the current single-server production setup, deploy backend and frontend changes with:

```bash
cd ~/ItsMe
scripts/deploy-production.sh
```

The script backs up `/opt/ai-avatar-pipeline`, syncs the repository without secrets or dependency folders, updates backend dependencies, runs Alembic migrations, builds the frontend, restarts API/worker/beat/frontend services, and checks the public health endpoints.

## Migrations

Run migrations exactly once per release:

```powershell
scripts\run-migrations.ps1
```

or:

```bash
scripts/run-migrations.sh
```

The durable trial entitlement migration adds `stripe_subscription_id`, `trial_started_at`, `trial_ends_at`, and `trial_used_at` to users. Deploy backend code and run migrations before processing new Stripe subscription webhooks.

## Processes

API:

```bash
cd backend
./.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Workers:

```bash
scripts/start-worker.sh default
scripts/start-worker.sh avatar
scripts/start-worker.sh voice
scripts/start-worker.sh video
scripts/start-worker.sh billing
scripts/start-worker.sh maintenance
scripts/start-worker.sh webhooks
```

Beat scheduler:

```bash
cd backend
./.venv/bin/python -m celery -A app.core.celery_app.celery_app beat --loglevel=INFO
```

`scripts/start-worker.sh` uses `./.venv/bin/python` from `backend/` by default. Override with `PYTHON_BIN` only when the deployment uses a different virtualenv path.

## Verification

- `/api/v1/health` returns `healthy`.
- `/api/v1/ready` returns `ready`.
- `/api/v1/startup-checks` returns only redacted check names and status.
- `/api/v1/internal/startup-checks` returns detailed checks only from allowed internal networks with `X-Internal-Token`.
- `/api/v1/metrics` returns Prometheus text only when enabled, from allowed internal networks, and with a valid bearer token.
- Stripe test-mode webhook reaches `/api/v1/billing/webhook/stripe`.
- A staging user can sign up, create a dataset, create an avatar, and generate a video.
- Password reset and email verification links are delivered through Brevo and complete successfully.
- CSP report-only logs do not show violations for login, onboarding capture, upload, Stripe checkout, video preview, or dashboard history.

## Operations

- Import `infra/prometheus-alerts.yml` into Prometheus-compatible alerting.
- Build the production dashboard from `docs/operational-dashboard.md`.
- Keep `/api/v1/metrics` private to internal networks and bearer-token protected.
- Use `docs/email-delivery.md` for Zoho Mail, Brevo, DNS, sender, and monitoring setup.
- Use `docs/runbooks/onboarding-paywall-trial.md` for entitlement, trial, and rollback validation.
