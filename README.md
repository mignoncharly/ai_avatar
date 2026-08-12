# ItsMe

Production-oriented SaaS scaffold for generating AI avatar videos from datasets, topics, and scripts.

## Current Phase Included

- FastAPI backend with health and readiness endpoints.
- Celery app with Redis broker/result backend.
- PostgreSQL session and Alembic migration bootstrap.
- Next.js dashboard shell with TailwindCSS.
- Signup, login, JWT authentication, bcrypt password hashing, and protected user routes.
- Database-backed user model and dashboard summary endpoint.
- Dataset upload URL generation, validation queueing, and media validation.
- Avatar clone creation with ElevenLabs voice cloning and HeyGen Digital Twin submission.
- Topic/script video generation with OpenAI script generation, ElevenLabs TTS, HeyGen rendering, Supabase Storage, and credit deduction.
- Persistent job records, retry endpoints, progress polling, history filters, video preview, and signed downloads.
- Stripe subscription checkout, credit-pack checkout, customer portal, signed webhooks, plan catalog, and auditable credit ledger.
- Plan-based rate limiting, ownership guards, audit logs, request IDs, security headers, safe error envelopes, and account security settings.
- Production release scripts, startup checks, JSON logs, metrics, error tracking hooks, queue-specific worker scripts, deployment docs, and backup/rollback runbooks.
- Queue-separated workers, provider throttles, protected internal queue/provider health endpoints, stuck-job reconciliation, job idempotency, and detailed job event timelines.
- Advanced SaaS features: multilingual scripts, script templates, teams, role-based member management, API keys, signed outbound webhooks, and brand settings.
- Environment template and CI workflow.

## Local Setup Without Docker

1. Copy `.env.example` to `.env`.
2. Update `DATABASE_URL` and `REDIS_URL` for your local PostgreSQL and Redis instances.
3. Configure `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_STORAGE_BUCKET` before testing uploads.
4. Configure `OPENAI_API_KEY`, `OPENAI_MODEL`, `ELEVENLABS_API_KEY`, and `HEYGEN_API_KEY` before testing provider-backed clone and video generation.
5. Configure `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, and Stripe recurring price IDs for `STRIPE_STARTER_PRICE_ID`, `STRIPE_CREATOR_PRICE_ID`, and `STRIPE_PRO_PRICE_ID` before using subscriptions.
6. Install FFmpeg locally and ensure `ffmpeg` and `ffprobe` are available on `PATH`.
7. Install backend dependencies:

```bash
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python run.py
```

8. Install frontend dependencies:

```bash
cd frontend
npm install
npm run dev
```

Backend:

```text
http://localhost:8000/api/v1/health
http://localhost:8000/api/v1/ready
```

Frontend:

```text
http://localhost:3000
```

## Phase 10 Notes

Phase 10 adds `/api/v1/templates`, `/api/v1/teams`, `/api/v1/webhooks`, `/api/v1/api-keys`, and `/api/v1/public/scripts/generate`. Run a dedicated `webhooks` Celery queue in production if customer webhook delivery should not compete with video rendering jobs.

## Scaling Notes

Phase 9 adds `job_events`, `/api/v1/jobs/{job_id}/events`, queue-specific worker definitions, provider-specific throttles, protected `/api/v1/internal/queues` and `/api/v1/internal/provider-health`, scheduled stuck-job reconciliation, and History page timeline expansion. See `docs/scaling.md` and `docs/service-boundaries.md`.

## Deployment Notes

Phase 8 adds provider-neutral deployment assets without Docker or Kubernetes. Use `scripts/release-check.*` before release, `scripts/run-migrations.*` during release, `scripts/start-worker.*` for queue-specific Celery workers, and `docs/deployment.md` plus `docs/runbooks/` for rollback, backup/restore, Stripe webhook, staging smoke-test, and load-test procedures.

## Security Notes

Phase 7 adds Redis-backed rate limiting with an in-memory fallback for local development, using IP limits for auth routes and user-plan limits for authenticated routes. Cross-user resource access now returns `403`, sensitive auth/billing actions are stored in `audit_logs`, and every error response includes a request ID for tracing.

## Billing Notes

Phase 6 exposes `/api/v1/billing/plans`, `/api/v1/billing/summary`, Stripe Checkout endpoints for subscriptions and credit packs, a Stripe Customer Portal endpoint, and `/api/v1/billing/webhook/stripe`. Webhooks require the raw request body and a valid `Stripe-Signature`; duplicate Stripe event IDs are ignored after processing. Credit purchases and video-generation debits are recorded in `credit_transactions`.

## Job and History Notes

Phase 5 persists async work in `jobs`, exposes `/api/v1/jobs` plus retry support, and adds `/api/v1/history/videos` and `/api/v1/history/usage` with basic filtering and pagination. The dashboard polls recent jobs, and the History page can preview or download completed videos through short-lived signed URLs.

## Supabase Storage Notes

The dashboard uploads files through short-lived backend signed upload URLs. The backend stores media in a private Supabase Storage bucket with the service-role key. Keep `SUPABASE_SERVICE_ROLE_KEY` only in `backend\.env`.

## HeyGen Digital Twin Consent

HeyGen Digital Twin creation requires consent from the same person in the training footage. The Create Clone page asks users to upload or record a short consent video; the backend stores it in Supabase Storage and generates the temporary HeyGen-accessible URL automatically. `HEYGEN_DEFAULT_CONSENT_VIDEO_URL` remains available only as a fallback for internal testing.

## Video Generation Notes

Phase 4 video generation requires:

- A ready avatar with both `elevenlabs_voice_id` and `heygen_avatar_id`.
- Enough `users.credits_balance` to cover the estimated video cost.
- Supabase Storage credentials for storing generated voice audio and final videos.
- OpenAI for topic-to-script generation.
- ElevenLabs for text-to-speech.
- HeyGen for avatar video generation.

Credits can be added through Stripe credit packs or by inserting auditable rows through the credit ledger in local development.
