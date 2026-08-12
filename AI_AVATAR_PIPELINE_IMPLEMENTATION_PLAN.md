# AI Avatar Pipeline SaaS Implementation Plan

## Product Scope

Build a production-oriented web SaaS for creating AI avatar clones and generating videos from topics or scripts. The platform uses Next.js for the dashboard, FastAPI for the API, PostgreSQL for persistence, Redis and Celery for asynchronous jobs, S3 for file storage, OpenAI for script generation, ElevenLabs for voice cloning and speech generation, HeyGen for avatar and video generation, and Stripe for subscriptions and credit packs.

The MVP is not a throwaway prototype. It must include secure authentication, user isolation, durable database state, asynchronous processing, billing-aware credit checks, upload validation, job tracking, status polling, and a usable dashboard.

## Architecture Principles

- Keep the API stateless and put long-running work into Celery jobs.
- Store all uploaded and generated media in S3, not on local disk.
- Store all business state in PostgreSQL.
- Use Redis for Celery broker/result backend, rate limiting, and short-lived counters.
- Treat external AI providers as unreliable dependencies: add retries, timeouts, idempotency, and clear failure states.
- Enforce user ownership on every resource query and mutation.
- Deduct credits only at well-defined lifecycle points and make deductions auditable.
- Prefer modular monolith structure first, then split into services when scale requires it.

## Phase 0: Project Setup and Architecture Foundation

### Goal

Create the backend and frontend foundations, environment management, local development workflow, and deployment-ready project structure.

### Features to Implement

- Monorepo or two-app workspace with `backend/` and `frontend/`.
- FastAPI app skeleton with health checks.
- Next.js app skeleton with TailwindCSS.
- Shared environment variable strategy.
- Logging baseline.
- CI pipeline for linting, type checks, and tests.

### Backend Tasks

- Create FastAPI application factory.
- Add settings management using Pydantic settings.
- Add structured logging.
- Add exception handler middleware.
- Add CORS configuration restricted by `FRONTEND_URL`.
- Add `/health` and `/ready` endpoints.
- Add Celery app bootstrap.
- Add database session bootstrap, even before models are complete.
- Add S3, Redis, and provider client configuration wrappers.

### Frontend Tasks

- Create Next.js application.
- Configure TailwindCSS.
- Add layout shell for dashboard pages.
- Add API client wrapper.
- Add environment config for API base URL.
- Add baseline error boundary and loading UI.

### Database Changes

- Create initial Alembic setup.
- Add empty baseline migration.
- Configure database URL from `DATABASE_URL`.

### API Endpoints

- `GET /health`
- `GET /ready`
- `GET /api/v1/version`

### Worker/Background Jobs

- Add Celery worker entrypoint.
- Add test task `debug.ping`.
- Configure queues:
  - `default`
  - `voice`
  - `video`
  - `avatar`
  - `billing`

### External Integrations

- No real provider calls yet.
- Validate that required environment variables can be loaded.

### Security Requirements

- Do not commit `.env`.
- Add `.env.example`.
- Require explicit production secrets.
- Disable permissive CORS in production.
- Add dependency scanning in CI if available.

### Testing Requirements

- Backend smoke test for health endpoint.
- Frontend smoke test for initial page render.
- CI runs backend tests and frontend checks.

### Acceptance Criteria

- API health endpoint returns healthy.
- Worker can execute a debug task.
- Frontend can reach backend API.
- Environment variables are documented in `.env.example`.

### Files/Folders to Create or Update

- `backend/app/main.py`
- `backend/app/config.py`
- `backend/app/core/logging.py`
- `backend/app/core/celery_app.py`
- `backend/app/db/session.py`
- `backend/app/api/router.py`
- `backend/app/api/routes/health.py`
- `backend/requirements.txt`
- `backend/alembic.ini`
- `backend/migrations/`
- `frontend/app/`
- `frontend/components/`
- `frontend/lib/api.ts`
- `frontend/tailwind.config.ts`
- `.env.example`
- `.gitignore`
- `.github/workflows/ci.yml`

## Phase 1: Authentication, Users, Database, and Base Dashboard

### Goal

Implement secure user accounts, JWT authentication, user persistence, and the authenticated dashboard shell.

### Features to Implement

- Signup.
- Login.
- JWT access token.
- Password hashing with bcrypt.
- Authenticated user profile endpoint.
- Dashboard base with plan, credits, video count, avatar count, and recent jobs placeholders.

### Backend Tasks

- Add SQLAlchemy models for users.
- Add password hashing service.
- Add JWT creation and verification.
- Add auth dependency that resolves `current_user`.
- Add user repository methods.
- Add auth routes.
- Add user profile route.
- Add validation for duplicate email.
- Add token expiration.

### Frontend Tasks

- Signup page.
- Login page.
- Authenticated dashboard layout.
- Store JWT securely in an HTTP-only cookie if backend and frontend deployment allow it.
- If using bearer token in browser storage initially, document the risk and migrate to HTTP-only cookies before production.
- Add logout.
- Add protected route handling.
- Add dashboard cards for plan and credits.

### Database Changes

Create `users`:

- `id UUID PK`
- `email VARCHAR UNIQUE NOT NULL`
- `password_hash TEXT NOT NULL`
- `plan VARCHAR NOT NULL DEFAULT 'free'`
- `credits_balance INTEGER NOT NULL DEFAULT 0`
- `stripe_customer_id VARCHAR NULL`
- `subscription_status VARCHAR NOT NULL DEFAULT 'inactive'`
- `created_at TIMESTAMPTZ NOT NULL`
- `updated_at TIMESTAMPTZ NOT NULL`

Indexes:

- `idx_users_email`
- `idx_users_stripe_customer_id`

### API Endpoints

- `POST /api/v1/auth/signup`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/logout`
- `GET /api/v1/users/me`
- `GET /api/v1/dashboard/summary`

### Worker/Background Jobs

- None required.

### External Integrations

- None required.

### Security Requirements

- Hash passwords with bcrypt.
- Never log passwords or JWTs.
- Use strong `JWT_SECRET_KEY`.
- Set access token expiration.
- Enforce HTTPS in production.
- Add login rate limiting in a later phase, but design routes for it now.

### Testing Requirements

- Signup succeeds.
- Duplicate signup fails.
- Login succeeds with correct password.
- Login fails with incorrect password.
- Protected route rejects missing or invalid token.
- User profile returns only authenticated user's data.

### Acceptance Criteria

- A user can sign up, log in, and access dashboard.
- Invalid credentials are rejected.
- Password hashes are not reversible and are never returned by API.
- Dashboard summary returns authenticated user metadata.

### Files/Folders to Create or Update

- `backend/app/models/user.py`
- `backend/app/schemas/auth.py`
- `backend/app/schemas/user.py`
- `backend/app/services/auth_service.py`
- `backend/app/repositories/user_repository.py`
- `backend/app/api/dependencies/auth.py`
- `backend/app/api/routes/auth.py`
- `backend/app/api/routes/users.py`
- `backend/app/api/routes/dashboard.py`
- `frontend/app/login/page.tsx`
- `frontend/app/signup/page.tsx`
- `frontend/app/dashboard/page.tsx`
- `frontend/lib/auth.ts`

## Phase 2: Storage, Uploads, and Dataset Validation

### Goal

Allow authenticated users to upload audio and video datasets, store them in S3, validate quality, and persist dataset records.

### Features to Implement

- Presigned upload flow or backend multipart upload.
- Dataset record creation.
- Video validation with FFmpeg and OpenCV.
- Audio validation with FFmpeg and signal checks.
- User-facing validation result.
- Clear rejection message: "Your dataset does not meet the required criteria."

### Backend Tasks

- Add S3 storage service.
- Add dataset model and repository.
- Add upload API.
- Add dataset validation service.
- Add file type and size validation.
- Generate deterministic S3 keys by user and dataset ID.
- Save validation report as JSON.
- Protect all dataset routes by `current_user`.

### Frontend Tasks

- Create My Clone page.
- Upload video and audio fields.
- Clone name field.
- Dataset quality guidance.
- Upload progress bar.
- Validation status states:
  - `uploading`
  - `analyzing dataset`
  - `failed`
  - `ready`
- Display validation errors.

### Database Changes

Create `datasets`:

- `id UUID PK`
- `user_id UUID FK users.id NOT NULL`
- `video_url TEXT NOT NULL`
- `audio_url TEXT NOT NULL`
- `video_s3_key TEXT NOT NULL`
- `audio_s3_key TEXT NOT NULL`
- `validation_status VARCHAR NOT NULL`
- `validation_report JSONB NULL`
- `created_at TIMESTAMPTZ NOT NULL`
- `updated_at TIMESTAMPTZ NOT NULL`

Indexes:

- `idx_datasets_user_id`
- `idx_datasets_validation_status`

### API Endpoints

- `POST /api/v1/datasets`
- `POST /api/v1/datasets/{dataset_id}/upload-url`
- `POST /api/v1/datasets/{dataset_id}/complete-upload`
- `GET /api/v1/datasets/{dataset_id}`
- `GET /api/v1/datasets`
- `POST /api/v1/datasets/{dataset_id}/validate`

### Worker/Background Jobs

- `datasets.validate_dataset`
- `datasets.validate_video`
- `datasets.validate_audio`

### External Integrations

- AWS S3.
- FFmpeg.
- OpenCV.

### Security Requirements

- Reject files with invalid MIME type.
- Reject oversized uploads.
- Use private S3 objects by default.
- Generate time-limited signed URLs for upload and preview.
- Enforce dataset ownership by `user_id`.
- Never allow user-provided S3 keys directly.

### Testing Requirements

- Upload URL requires authentication.
- Dataset list returns only current user's datasets.
- Invalid file type is rejected.
- Low-resolution video fails validation.
- Short audio fails validation.
- Validation report contains actionable reasons.

### Acceptance Criteria

- User can create a dataset upload session.
- Uploaded files are stored under user-specific S3 keys.
- Dataset validation runs asynchronously.
- Bad data shows the exact required rejection message.
- Validation state is persisted and visible in dashboard.

### Files/Folders to Create or Update

- `backend/app/models/dataset.py`
- `backend/app/schemas/dataset.py`
- `backend/app/repositories/dataset_repository.py`
- `backend/app/services/storage_service.py`
- `backend/app/services/dataset_validation_service.py`
- `backend/app/services/media_probe_service.py`
- `backend/app/api/routes/datasets.py`
- `backend/app/workers/dataset_tasks.py`
- `frontend/app/dashboard/create-clone/page.tsx`
- `frontend/components/uploads/FileUpload.tsx`
- `frontend/components/uploads/UploadProgress.tsx`

## Phase 3: Avatar/Clone Creation Pipeline

### Goal

Create a full avatar cloning workflow that uses validated datasets, creates/clones a voice with ElevenLabs, creates an avatar with HeyGen, stores provider IDs, and tracks status.

### Features to Implement

- Avatar creation request from validated dataset.
- ElevenLabs voice clone creation.
- HeyGen avatar creation.
- Avatar status tracking.
- My Clones page.
- Retry failed avatar job.

### Backend Tasks

- Add avatar model and repository.
- Add ElevenLabs client.
- Add HeyGen client for avatar creation.
- Add avatar orchestration service.
- Add Celery chain for voice creation then avatar creation.
- Persist provider IDs and failure reasons.
- Make avatar status transitions explicit.

### Frontend Tasks

- Complete Create My Clone flow.
- My Clones page.
- Show clone status:
  - `processing`
  - `ready`
  - `failed`
- Show avatar name and creation date.
- Add "Use" button for ready avatars.
- Add retry button for failed avatars.

### Database Changes

Create `avatars`:

- `id UUID PK`
- `user_id UUID FK users.id NOT NULL`
- `dataset_id UUID FK datasets.id NOT NULL`
- `name VARCHAR NOT NULL`
- `heygen_avatar_id VARCHAR NULL`
- `elevenlabs_voice_id VARCHAR NULL`
- `status VARCHAR NOT NULL`
- `failure_reason TEXT NULL`
- `created_at TIMESTAMPTZ NOT NULL`
- `updated_at TIMESTAMPTZ NOT NULL`

Indexes:

- `idx_avatars_user_id`
- `idx_avatars_status`
- `idx_avatars_dataset_id`

### API Endpoints

- `POST /api/v1/avatars`
- `GET /api/v1/avatars`
- `GET /api/v1/avatars/{avatar_id}`
- `POST /api/v1/avatars/{avatar_id}/retry`
- `DELETE /api/v1/avatars/{avatar_id}`

### Worker/Background Jobs

- `avatars.create_avatar_pipeline`
- `avatars.create_elevenlabs_voice`
- `avatars.create_heygen_avatar`
- `avatars.mark_avatar_failed`

### External Integrations

- ElevenLabs voice cloning API.
- HeyGen avatar creation API.
- S3 signed URLs for provider input files.

### Security Requirements

- Only validated datasets can be used for avatar creation.
- Dataset and avatar must belong to same user.
- Provider IDs must not be accepted from client input.
- Avatar deletion must only affect current user's avatar.
- Signed dataset URLs should be short-lived.

### Testing Requirements

- Cannot create avatar from another user's dataset.
- Cannot create avatar from invalid dataset.
- Provider API failure marks avatar failed.
- Retry requeues failed avatar.
- Avatar list is user-isolated.

### Acceptance Criteria

- User can create a clone from a validated dataset.
- Avatar pipeline runs asynchronously.
- Successful provider responses store `heygen_avatar_id` and `elevenlabs_voice_id`.
- Failed provider responses are visible to the user in safe language.
- Ready avatars can be selected for video generation.

### Files/Folders to Create or Update

- `backend/app/models/avatar.py`
- `backend/app/schemas/avatar.py`
- `backend/app/repositories/avatar_repository.py`
- `backend/app/services/voice_service.py`
- `backend/app/services/video_service.py`
- `backend/app/services/avatar_orchestrator.py`
- `backend/app/api/routes/avatars.py`
- `backend/app/workers/avatar_tasks.py`
- `frontend/app/dashboard/clones/page.tsx`
- `frontend/components/avatars/AvatarCard.tsx`
- `frontend/components/avatars/AvatarStatusBadge.tsx`

## Phase 4: Video Generation Pipeline

### Goal

Generate videos from a topic or full script using OpenAI, ElevenLabs, HeyGen, S3, Celery, and PostgreSQL.

### Features to Implement

- Generate from topic.
- Generate from full script.
- Script generation with OpenAI when topic is provided.
- Voice audio generation using avatar's ElevenLabs voice.
- Store generated audio in S3.
- Generate HeyGen video using avatar ID and audio URL.
- Poll HeyGen until completion.
- Download/store final video in S3.
- Track credits used.

### Backend Tasks

- Add video model and repository.
- Add LLM service.
- Add video generation orchestrator.
- Add credit estimate service.
- Add HeyGen video generation client methods.
- Add ElevenLabs text-to-speech client methods.
- Add S3 upload for generated audio and final video.
- Add status transitions for videos.
- Add idempotency key support for generation requests.

### Frontend Tasks

- Generate Video page.
- Text area for topic or script.
- Toggle between topic and script mode.
- Avatar selector.
- Optional language selector.
- Optional template selector placeholder only if backed by API data.
- Generate button.
- Progress state display.
- Remaining credits display.

### Database Changes

Create `videos`:

- `id UUID PK`
- `user_id UUID FK users.id NOT NULL`
- `avatar_id UUID FK avatars.id NOT NULL`
- `input_type VARCHAR NOT NULL`
- `topic TEXT NULL`
- `script TEXT NOT NULL`
- `audio_url TEXT NULL`
- `audio_s3_key TEXT NULL`
- `video_url TEXT NULL`
- `video_s3_key TEXT NULL`
- `heygen_video_id VARCHAR NULL`
- `status VARCHAR NOT NULL`
- `credits_used INTEGER NOT NULL DEFAULT 0`
- `failure_reason TEXT NULL`
- `created_at TIMESTAMPTZ NOT NULL`
- `updated_at TIMESTAMPTZ NOT NULL`

Create `usage_logs`:

- `id UUID PK`
- `user_id UUID FK users.id NOT NULL`
- `action VARCHAR NOT NULL`
- `credits_used INTEGER NOT NULL`
- `resource_type VARCHAR NULL`
- `resource_id UUID NULL`
- `metadata JSONB NULL`
- `timestamp TIMESTAMPTZ NOT NULL`

Indexes:

- `idx_videos_user_id`
- `idx_videos_avatar_id`
- `idx_videos_status`
- `idx_usage_logs_user_id`
- `idx_usage_logs_timestamp`

### API Endpoints

- `POST /api/v1/videos`
- `GET /api/v1/videos`
- `GET /api/v1/videos/{video_id}`
- `GET /api/v1/videos/{video_id}/download-url`
- `POST /api/v1/videos/{video_id}/retry`
- `POST /api/v1/scripts/generate`
- `POST /api/v1/videos/estimate-credits`

### Worker/Background Jobs

- `videos.generate_video_pipeline`
- `videos.generate_script`
- `videos.generate_voice_audio`
- `videos.create_heygen_video`
- `videos.poll_heygen_video`
- `videos.store_final_video`
- `videos.mark_video_failed`

### External Integrations

- OpenAI for script generation.
- ElevenLabs for text-to-speech.
- HeyGen for video generation.
- S3 for generated audio and final video.

### Security Requirements

- Only ready avatars can generate videos.
- Avatar must belong to current user.
- Check credits before queueing.
- Prevent double submission with idempotency key.
- Do not expose provider API keys or raw provider errors.

### Testing Requirements

- Topic mode calls script generation.
- Script mode skips script generation.
- Insufficient credits rejects request.
- External provider failures mark video failed.
- Final video URL is private and served through signed URL.
- Video list is user-isolated.

### Acceptance Criteria

- User can generate a video from a topic or script.
- Pipeline completes without blocking API request.
- User can see processing status.
- Final video is stored in S3 and downloadable via signed URL.
- Credits and usage logs are updated consistently.

### Files/Folders to Create or Update

- `backend/app/models/video.py`
- `backend/app/models/usage_log.py`
- `backend/app/schemas/video.py`
- `backend/app/schemas/script.py`
- `backend/app/repositories/video_repository.py`
- `backend/app/repositories/usage_repository.py`
- `backend/app/services/llm_service.py`
- `backend/app/services/video_orchestrator.py`
- `backend/app/services/credit_service.py`
- `backend/app/api/routes/videos.py`
- `backend/app/api/routes/scripts.py`
- `backend/app/workers/video_tasks.py`
- `frontend/app/dashboard/generate/page.tsx`
- `frontend/components/videos/VideoGenerationForm.tsx`
- `frontend/components/videos/GenerationProgress.tsx`

## Phase 5: Jobs, Polling, History, and User-Facing Status

### Goal

Make all asynchronous work observable, retryable, and understandable to users.

### Features to Implement

- Jobs table.
- Job status endpoint.
- Dashboard recent jobs.
- History page.
- Video preview and download.
- User-facing status messages.
- Retry option on failure.

### Backend Tasks

- Add job model and repository.
- Wrap every Celery pipeline in a persisted job record.
- Store job payload, result, status, attempts, and error summary.
- Add job progress updates.
- Add signed download URL endpoint.
- Add history filters and pagination.

### Frontend Tasks

- History page.
- Recent jobs widget.
- Polling hook for job/video/avatar status.
- Preview video component.
- Download button.
- Retry button on failed jobs.
- Show status messages:
  - `uploading`
  - `analyzing dataset`
  - `creating voice`
  - `creating avatar`
  - `generating script`
  - `generating voice`
  - `generating video`
  - `processing final video`
  - `ready`
  - `done`
  - `failed`

### Database Changes

Create `jobs`:

- `id UUID PK`
- `user_id UUID FK users.id NOT NULL`
- `type VARCHAR NOT NULL`
- `status VARCHAR NOT NULL`
- `resource_type VARCHAR NULL`
- `resource_id UUID NULL`
- `payload JSONB NOT NULL`
- `result JSONB NULL`
- `progress_step VARCHAR NULL`
- `attempts INTEGER NOT NULL DEFAULT 0`
- `failure_reason TEXT NULL`
- `created_at TIMESTAMPTZ NOT NULL`
- `updated_at TIMESTAMPTZ NOT NULL`

Indexes:

- `idx_jobs_user_id`
- `idx_jobs_type`
- `idx_jobs_status`
- `idx_jobs_resource`
- `idx_jobs_created_at`

### API Endpoints

- `GET /api/v1/jobs`
- `GET /api/v1/jobs/{job_id}`
- `POST /api/v1/jobs/{job_id}/retry`
- `GET /api/v1/history/videos`
- `GET /api/v1/history/usage`

### Worker/Background Jobs

- Existing dataset, avatar, and video jobs must update `jobs`.
- Add `jobs.retry_failed_job`.
- Add `jobs.cleanup_stale_processing_jobs`.

### External Integrations

- S3 signed URLs for video preview and download.

### Security Requirements

- Job payloads must not include secrets.
- Users can only read their own jobs.
- Retry endpoint must verify ownership of underlying resource.
- Signed download URLs must be short-lived.

### Testing Requirements

- Job is created when long-running operation starts.
- Job state changes as worker progresses.
- Failed jobs expose safe error message.
- Retry is not allowed for another user's job.
- History endpoint is paginated.

### Acceptance Criteria

- Users can track every long-running operation.
- Dashboard shows recent job activity.
- History page shows generated videos and status.
- Failed operations can be retried where safe.

### Files/Folders to Create or Update

- `backend/app/models/job.py`
- `backend/app/schemas/job.py`
- `backend/app/repositories/job_repository.py`
- `backend/app/services/job_service.py`
- `backend/app/api/routes/jobs.py`
- `backend/app/api/routes/history.py`
- `backend/app/workers/job_tasks.py`
- `frontend/app/dashboard/history/page.tsx`
- `frontend/components/jobs/JobStatus.tsx`
- `frontend/components/jobs/RecentJobs.tsx`
- `frontend/components/videos/VideoHistoryTable.tsx`

## Phase 6: Stripe Subscriptions and Credits

### Goal

Implement paid plans, credit packs, Stripe Checkout, webhooks, and credit ledger behavior.

### Features to Implement

- Starter, Creator, Pro subscriptions.
- Enterprise contact/manual handling.
- Credit pack purchases.
- Stripe Checkout sessions.
- Stripe customer portal.
- Webhooks for subscription and payment events.
- Credit balance updates.
- Plan limits.
- Upgrade and downgrade support.

### Backend Tasks

- Add billing models.
- Add Stripe service.
- Add Checkout session creation.
- Add webhook handler with signature verification.
- Map Stripe price IDs to internal plans.
- Add credit ledger.
- Add monthly credit/video allowance logic.
- Add billing summary endpoint.
- Add overage/credit-pack purchase path.

### Frontend Tasks

- Billing page.
- Pricing cards.
- Current plan display.
- Checkout redirect.
- Manage subscription button.
- Credit purchase UI.
- Plan limit warnings.

### Database Changes

Create `plans`:

- `id UUID PK`
- `code VARCHAR UNIQUE NOT NULL`
- `name VARCHAR NOT NULL`
- `monthly_price_cents INTEGER NOT NULL`
- `included_video_count INTEGER NULL`
- `included_voice_minutes INTEGER NULL`
- `included_avatar_count INTEGER NULL`
- `max_resolution VARCHAR NOT NULL`
- `watermark_enabled BOOLEAN NOT NULL`
- `rate_limit_rps INTEGER NOT NULL`
- `stripe_price_id VARCHAR NULL`
- `created_at TIMESTAMPTZ NOT NULL`

Create `billing_events`:

- `id UUID PK`
- `stripe_event_id VARCHAR UNIQUE NOT NULL`
- `type VARCHAR NOT NULL`
- `payload JSONB NOT NULL`
- `processed_at TIMESTAMPTZ NULL`
- `created_at TIMESTAMPTZ NOT NULL`

Create `credit_transactions`:

- `id UUID PK`
- `user_id UUID FK users.id NOT NULL`
- `type VARCHAR NOT NULL`
- `amount INTEGER NOT NULL`
- `balance_after INTEGER NOT NULL`
- `source VARCHAR NOT NULL`
- `resource_type VARCHAR NULL`
- `resource_id UUID NULL`
- `stripe_payment_intent_id VARCHAR NULL`
- `metadata JSONB NULL`
- `created_at TIMESTAMPTZ NOT NULL`

Indexes:

- `idx_credit_transactions_user_id`
- `idx_credit_transactions_created_at`
- `idx_billing_events_stripe_event_id`
- `idx_plans_code`

### API Endpoints

- `GET /api/v1/billing/plans`
- `GET /api/v1/billing/summary`
- `POST /api/v1/billing/checkout/subscription`
- `POST /api/v1/billing/checkout/credits`
- `POST /api/v1/billing/customer-portal`
- `POST /api/v1/billing/webhook/stripe`

### Worker/Background Jobs

- `billing.process_stripe_event`
- `billing.apply_monthly_plan_credits`
- `billing.reconcile_subscription_status`

### External Integrations

- Stripe Checkout.
- Stripe Billing.
- Stripe Customer Portal.
- Stripe Webhooks.

### Security Requirements

- Verify Stripe webhook signatures in production.
- Store and process each Stripe event idempotently.
- Do not trust plan or price values from client.
- Use server-side price ID mapping.
- Use transactions or row locks when updating credit balance.

### Testing Requirements

- Checkout session creation returns valid redirect URL.
- Webhook rejects invalid signature.
- Duplicate webhook event is ignored safely.
- Credit purchase increments balance once.
- Subscription cancellation updates status.
- Insufficient credits blocks video generation.

### Acceptance Criteria

- Users can subscribe to Starter, Creator, or Pro.
- Users can buy credit packs.
- Stripe events update plan and credits.
- Credit balance is auditable through transactions.
- Billing page reflects current subscription and credits.

### Files/Folders to Create or Update

- `backend/app/models/plan.py`
- `backend/app/models/billing_event.py`
- `backend/app/models/credit_transaction.py`
- `backend/app/schemas/billing.py`
- `backend/app/repositories/billing_repository.py`
- `backend/app/repositories/credit_repository.py`
- `backend/app/services/billing_service.py`
- `backend/app/services/stripe_service.py`
- `backend/app/api/routes/billing.py`
- `backend/app/workers/billing_tasks.py`
- `frontend/app/dashboard/billing/page.tsx`
- `frontend/components/billing/PricingCards.tsx`
- `frontend/components/billing/CreditPacks.tsx`

## Phase 7: Rate Limiting, User Isolation, and Security Hardening

### Goal

Harden the application for production use by enforcing user isolation, rate limits, secure headers, audit logs, and robust authorization checks.

### Features to Implement

- Plan-based Redis rate limiting.
- Ownership guards for every resource.
- Secure response headers.
- Audit logging for sensitive actions.
- Centralized permission checks.
- Production-safe error handling.

### Backend Tasks

- Add Redis rate limiter middleware/dependency.
- Add ownership policy utilities.
- Review every query for `user_id` scoping.
- Add audit log model and service.
- Add request ID propagation.
- Add security headers.
- Add API timeout settings for external requests.
- Add input length limits for scripts and topics.

### Frontend Tasks

- Show plan limit warnings.
- Show rate limit error messages.
- Handle `401`, `403`, `409`, `422`, and `429` consistently.
- Add account settings page for security-related user info.

### Database Changes

Create `audit_logs`:

- `id UUID PK`
- `user_id UUID FK users.id NULL`
- `action VARCHAR NOT NULL`
- `ip_address VARCHAR NULL`
- `user_agent TEXT NULL`
- `metadata JSONB NULL`
- `created_at TIMESTAMPTZ NOT NULL`

Indexes:

- `idx_audit_logs_user_id`
- `idx_audit_logs_action`
- `idx_audit_logs_created_at`

### API Endpoints

- No major new product endpoints required.
- Add `GET /api/v1/security/session` if needed.

### Worker/Background Jobs

- `security.cleanup_old_rate_limit_keys` if required.
- `security.export_audit_logs` for admin/internal use later.

### External Integrations

- Redis for rate limiting.

### Security Requirements

- Starter: 1 request per second.
- Creator: 5 requests per second.
- Pro: 20 requests per second.
- Use `user_id` as rate limit key for authenticated routes.
- Use IP address as rate limit key for unauthenticated auth routes.
- Reject cross-user resource access with `403`.
- Add CSRF protection if using cookie-based auth.
- Use SameSite and Secure cookies in production.
- Add strict CORS allowlist.

### Testing Requirements

- User cannot access another user's avatar, dataset, video, job, or billing state.
- Rate limits produce `429`.
- Auth endpoints are rate-limited by IP.
- Protected routes require valid token.
- Error responses do not leak stack traces.

### Acceptance Criteria

- Every protected route enforces authentication.
- Every resource query is user-scoped.
- Plan-specific rate limits work.
- Security-sensitive actions are audit logged.
- Production errors are safe and traceable through request IDs.

### Files/Folders to Create or Update

- `backend/app/middleware/rate_limit.py`
- `backend/app/middleware/security_headers.py`
- `backend/app/middleware/request_id.py`
- `backend/app/models/audit_log.py`
- `backend/app/services/audit_service.py`
- `backend/app/security/ownership.py`
- `backend/app/security/policies.py`
- `frontend/lib/errors.ts`
- `frontend/app/dashboard/settings/page.tsx`

## Phase 8: Production Deployment

### Goal

Deploy the full SaaS reliably with production infrastructure, monitoring, secrets, migrations, and backup strategy.

### Features to Implement

- Managed PostgreSQL.
- Managed Redis.
- S3 bucket with lifecycle policy.
- Backend deployment.
- Worker deployment.
- Frontend deployment.
- HTTPS and domain setup.
- Observability.
- Backup and recovery procedures.

### Backend Tasks

- Add migration command for release process.
- Add startup checks.
- Add structured JSON logs.
- Add metrics endpoint if using Prometheus.
- Add Sentry or equivalent error tracking.
- Configure worker concurrency per queue.

### Frontend Tasks

- Configure production environment.
- Add frontend error tracking.
- Add production build checks.
- Add CDN/cache policy for static assets.

### Database Changes

- Add production migration workflow.
- Add backup policy.
- Add connection pool settings.
- Add indexes identified from query plans.

### API Endpoints

- Existing endpoints only.
- Protect `/metrics` if exposed.

### Worker/Background Jobs

- Deploy dedicated worker processes:
  - `worker-default`
  - `worker-avatar`
  - `worker-voice`
  - `worker-video`
  - `worker-billing`
- Add beat scheduler for periodic reconciliation tasks.

### External Integrations

- AWS S3.
- Managed PostgreSQL.
- Managed Redis.
- Stripe production mode.
- OpenAI production keys.
- ElevenLabs production keys.
- HeyGen production keys.
- Error tracking provider.

### Security Requirements

- HTTPS only.
- Production secrets in secret manager.
- No debug mode.
- Least-privilege AWS IAM user/role for S3.
- S3 bucket private by default.
- Webhook endpoints protected by provider signature verification.
- Database not publicly accessible unless IP restricted.

### Testing Requirements

- Staging deployment test.
- Migration dry run.
- End-to-end signup to video generation test.
- Stripe test-mode webhook test.
- Backup restore drill.
- Load test for upload, polling, and dashboard endpoints.

### Acceptance Criteria

- Production deployment can be recreated from infrastructure config.
- API, frontend, workers, database, Redis, and S3 are live.
- End-to-end video generation works in staging.
- Logs and errors are observable.
- Rollback procedure is documented.

### Files/Folders to Create or Update

- `infra/`
- `infra/README.md`
- `scripts/run-migrations.sh`
- `scripts/release-check.sh`
- `docs/deployment.md`
- `docs/runbooks/`

## Phase 9: Scaling Workers and Service Separation

### Goal

Scale the platform beyond the initial monolith by separating queues, improving throughput, and preparing for future microservices.

### Features to Implement

- Queue-specific workers.
- Worker autoscaling strategy.
- Provider-specific concurrency limits.
- Dead letter queue behavior.
- Job reconciliation.
- Service boundary definitions.

### Backend Tasks

- Split Celery tasks by queue.
- Add provider rate limit guards.
- Add job lock/idempotency mechanisms.
- Add scheduled reconciler for stuck jobs.
- Add provider health checks.
- Add internal service interfaces for future extraction.

### Frontend Tasks

- Improve progress visibility for longer queues.
- Show estimated wait states when queues are busy.
- Show priority generation labels for eligible plans.

### Database Changes

- Add indexes for high-volume job and video queries.
- Add optional `job_events` table for detailed progress timeline.

Create `job_events`:

- `id UUID PK`
- `job_id UUID FK jobs.id NOT NULL`
- `event_type VARCHAR NOT NULL`
- `message TEXT NULL`
- `metadata JSONB NULL`
- `created_at TIMESTAMPTZ NOT NULL`

### API Endpoints

- `GET /api/v1/jobs/{job_id}/events`
- Internal admin endpoints later:
  - `GET /internal/queues`
  - `GET /internal/provider-health`

### Worker/Background Jobs

- Dedicated workers:
  - `worker-voice`
  - `worker-video`
  - `worker-avatar`
  - `worker-billing`
  - `worker-maintenance`
- Periodic tasks:
  - `jobs.reconcile_stuck_jobs`
  - `videos.reconcile_provider_status`
  - `billing.reconcile_subscriptions`
  - `storage.cleanup_orphaned_uploads`

### External Integrations

- Provider-specific throttling for OpenAI, ElevenLabs, and HeyGen.
- Optional monitoring for queue depth and latency.

### Security Requirements

- Internal endpoints must not be public.
- Service-to-service calls must use internal auth when services are split.
- Queue payloads must not contain secrets.

### Testing Requirements

- Queue routing tests.
- Stuck job reconciliation tests.
- Idempotency tests.
- Worker retry tests.
- Load tests for concurrent video jobs.

### Acceptance Criteria

- Workers can scale independently by queue.
- Slow video jobs do not block billing or auth.
- Stuck provider jobs are reconciled automatically.
- Queue depth and failure rates are observable.

### Files/Folders to Create or Update

- `backend/app/workers/queues.py`
- `backend/app/workers/schedules.py`
- `backend/app/models/job_event.py`
- `backend/app/repositories/job_event_repository.py`
- `backend/app/services/provider_rate_limit_service.py`
- `backend/app/services/reconciliation_service.py`
- `docs/scaling.md`
- `docs/service-boundaries.md`

## Phase 10: Advanced SaaS Features

### Goal

Add differentiated product capabilities for serious creators, agencies, SaaS users, and enterprise customers.

### Features to Implement

- Multilingual scripts.
- Script templates.
- Team accounts.
- Enterprise controls.
- Webhooks for generated videos.
- Brand assets.
- No-watermark plan support.
- Agency workflows.

### Backend Tasks

- Add templates model.
- Add language support in script generation.
- Add team and membership models.
- Add role-based access control.
- Add webhooks for completed videos.
- Add enterprise plan override support.

### Frontend Tasks

- Script template selector.
- Language selector.
- Team management page.
- Webhook settings page.
- Enterprise usage dashboard.
- Brand settings page.

### Database Changes

Create `script_templates`:

- `id UUID PK`
- `user_id UUID FK users.id NULL`
- `name VARCHAR NOT NULL`
- `description TEXT NULL`
- `template TEXT NOT NULL`
- `language VARCHAR NULL`
- `is_public BOOLEAN NOT NULL DEFAULT false`
- `created_at TIMESTAMPTZ NOT NULL`

Create `teams`:

- `id UUID PK`
- `name VARCHAR NOT NULL`
- `owner_user_id UUID FK users.id NOT NULL`
- `plan VARCHAR NOT NULL`
- `created_at TIMESTAMPTZ NOT NULL`

Create `team_members`:

- `id UUID PK`
- `team_id UUID FK teams.id NOT NULL`
- `user_id UUID FK users.id NOT NULL`
- `role VARCHAR NOT NULL`
- `created_at TIMESTAMPTZ NOT NULL`


Create `webhook_subscriptions`:

- `id UUID PK`
- `user_id UUID FK users.id NOT NULL`
- `target_url TEXT NOT NULL`
- `secret_hash TEXT NOT NULL`
- `events JSONB NOT NULL`
- `enabled BOOLEAN NOT NULL DEFAULT true`
- `created_at TIMESTAMPTZ NOT NULL`

### API Endpoints

- `GET /api/v1/templates`
- `POST /api/v1/templates`
- `PATCH /api/v1/templates/{template_id}`
- `DELETE /api/v1/templates/{template_id}`
- `GET /api/v1/teams`
- `POST /api/v1/teams`
- `POST /api/v1/teams/{team_id}/members`
- `PATCH /api/v1/teams/{team_id}/members/{member_id}`
- `DELETE /api/v1/teams/{team_id}/members/{member_id}`
- `POST /api/v1/webhooks`
- `GET /api/v1/webhooks`
- `DELETE /api/v1/webhooks/{webhook_id}`


### Worker/Background Jobs

- `webhooks.dispatch_event`
- `webhooks.retry_failed_delivery`
- `teams.aggregate_usage`


### External Integrations

- OpenAI multilingual script prompts.
- Provider settings for multilingual voice and avatar support.
- Customer webhook delivery.

### Security Requirements
.
- Add RBAC checks for team resources.
- Sign outgoing webhooks.

### Testing Requirements

- Template generation test.
- RBAC permission matrix tests.
- API key authentication tests.
- Webhook signature tests.
- Team resource isolation tests.

### Acceptance Criteria

- Users can generate multilingual scripts.
- Users can manage templates.
- Teams can collaborate with roles.
- Pro and Enterprise customers can use API access.
- Webhooks are delivered with retries and signatures.

### Files/Folders to Create or Update

- `backend/app/models/script_template.py`
- `backend/app/models/team.py`
- `backend/app/models/team_member.py`
- `backend/app/models/webhook_subscription.py`
- `backend/app/services/template_service.py`
- `backend/app/services/team_service.py`
- `backend/app/services/webhook_service.py`
- `backend/app/api/routes/templates.py`
- `backend/app/api/routes/teams.py`
- `backend/app/api/routes/webhooks.py`
- `backend/app/api/public/`
- `frontend/app/dashboard/templates/page.tsx`
- `frontend/app/dashboard/team/page.tsx`
- `frontend/app/dashboard/webhooks/page.tsx`

## Recommended Final Backend Folder Structure

```text
backend/
  app/
    main.py
    config.py
    api/
      router.py
      dependencies/
        auth.py
        db.py
        rate_limit.py
      routes/
        auth.py
        users.py
        dashboard.py
        datasets.py
        avatars.py
        videos.py
        scripts.py
        jobs.py
        history.py
        billing.py
        templates.py
        teams.py
        api_keys.py
        webhooks.py
      public/
        router.py
        videos.py
        avatars.py
    core/
      celery_app.py
      logging.py
      errors.py
      security.py
    db/
      base.py
      session.py
    middleware/
      request_id.py
      security_headers.py
      rate_limit.py
    models/
      user.py
      dataset.py
      avatar.py
      video.py
      job.py
      job_event.py
      usage_log.py
      plan.py
      billing_event.py
      credit_transaction.py
      audit_log.py
      script_template.py
      team.py
      team_member.py
      api_key.py
      webhook_subscription.py
    repositories/
      user_repository.py
      dataset_repository.py
      avatar_repository.py
      video_repository.py
      job_repository.py
      billing_repository.py
      credit_repository.py
    schemas/
      auth.py
      user.py
      dataset.py
      avatar.py
      video.py
      job.py
      billing.py
      common.py
    services/
      auth_service.py
      storage_service.py
      dataset_validation_service.py
      media_probe_service.py
      llm_service.py
      voice_service.py
      video_service.py
      avatar_orchestrator.py
      video_orchestrator.py
      credit_service.py
      billing_service.py
      stripe_service.py
      rate_limit_service.py
      audit_service.py
      webhook_service.py
    security/
      password.py
      jwt.py
      ownership.py
      policies.py
    workers/
      queues.py
      schedules.py
      dataset_tasks.py
      avatar_tasks.py
      video_tasks.py
      billing_tasks.py
      job_tasks.py
      webhook_tasks.py
    tests/
  migrations/
  requirements.txt
frontend/
```

## Recommended Final Frontend Folder Structure

```text
frontend/
  app/
    login/
      page.tsx
    signup/
      page.tsx
    dashboard/
      layout.tsx
      page.tsx
      create-clone/
        page.tsx
      clones/
        page.tsx
      generate/
        page.tsx
      history/
        page.tsx
      billing/
        page.tsx
      settings/
        page.tsx
      templates/
        page.tsx
      team/
        page.tsx
      api-keys/
        page.tsx
      webhooks/
        page.tsx
  components/
    layout/
    auth/
    dashboard/
    uploads/
    avatars/
    videos/
    jobs/
    billing/
    ui/
  lib/
    api.ts
    auth.ts
    errors.ts
    polling.ts
    format.ts
  hooks/
    useAuth.ts
    usePolling.ts
    useUpload.ts
  types/
    api.ts
  styles/
  tests/
```

## Detailed API Design

### Auth

- `POST /api/v1/auth/signup`
  - Body: `{ "email": "user@example.com", "password": "secret" }`
  - Returns: user profile and access token or sets auth cookie.
- `POST /api/v1/auth/login`
  - Body: `{ "email": "user@example.com", "password": "secret" }`
  - Returns: user profile and access token or sets auth cookie.
- `POST /api/v1/auth/logout`
  - Clears auth cookie or invalidates session token if refresh sessions are added.

### Dashboard

- `GET /api/v1/dashboard/summary`
  - Returns: plan, credits, avatar count, video count, recent jobs, subscription status.

### Datasets

- `POST /api/v1/datasets`
  - Creates dataset record and upload target metadata.
- `POST /api/v1/datasets/{dataset_id}/upload-url`
  - Returns signed upload URL for audio or video.
- `POST /api/v1/datasets/{dataset_id}/complete-upload`
  - Marks upload complete and queues validation.
- `GET /api/v1/datasets`
  - Lists current user's datasets.
- `GET /api/v1/datasets/{dataset_id}`
  - Returns dataset and validation report.
- `POST /api/v1/datasets/{dataset_id}/validate`
  - Requeues validation.

### Avatars

- `POST /api/v1/avatars`
  - Body: `{ "dataset_id": "...", "name": "Founder Clone" }`
  - Queues avatar creation.
- `GET /api/v1/avatars`
  - Lists current user's avatars.
- `GET /api/v1/avatars/{avatar_id}`
  - Returns avatar status.
- `POST /api/v1/avatars/{avatar_id}/retry`
  - Retries failed avatar pipeline.
- `DELETE /api/v1/avatars/{avatar_id}`
  - Soft delete recommended.

### Videos

- `POST /api/v1/videos`
  - Body: `{ "avatar_id": "...", "input_type": "topic", "topic": "..." }`
  - Body: `{ "avatar_id": "...", "input_type": "script", "script": "..." }`
  - Queues generation.
- `POST /api/v1/videos/estimate-credits`
  - Returns estimated credit cost.
- `GET /api/v1/videos`
  - Lists current user's videos.
- `GET /api/v1/videos/{video_id}`
  - Returns status and metadata.
- `GET /api/v1/videos/{video_id}/download-url`
  - Returns short-lived signed S3 URL.
- `POST /api/v1/videos/{video_id}/retry`
  - Retries failed generation.

### Jobs

- `GET /api/v1/jobs`
  - Paginated job list.
- `GET /api/v1/jobs/{job_id}`
  - Job details.
- `GET /api/v1/jobs/{job_id}/events`
  - Timeline of progress events.
- `POST /api/v1/jobs/{job_id}/retry`
  - Retries failed job if safe.

### Billing

- `GET /api/v1/billing/plans`
- `GET /api/v1/billing/summary`
- `POST /api/v1/billing/checkout/subscription`
- `POST /api/v1/billing/checkout/credits`
- `POST /api/v1/billing/customer-portal`
- `POST /api/v1/billing/webhook/stripe`

## Detailed Database Schema

Use UUID primary keys, `TIMESTAMPTZ`, explicit indexes, and foreign keys. Prefer soft deletion for user-visible resources after billing launches.

Core tables:

- `users`
- `datasets`
- `avatars`
- `videos`
- `jobs`
- `job_events`
- `usage_logs`
- `plans`
- `billing_events`
- `credit_transactions`
- `audit_logs`

Advanced tables:

- `script_templates`
- `teams`
- `team_members`
- `api_keys`
- `webhook_subscriptions`

Status enums should be enforced either through PostgreSQL enums or constrained strings:

- Dataset validation: `pending`, `uploading`, `validating`, `valid`, `invalid`, `failed`
- Avatar: `processing`, `ready`, `failed`
- Video: `processing`, `done`, `failed`
- Job: `queued`, `running`, `succeeded`, `failed`, `retrying`, `cancelled`
- Subscription: `inactive`, `trialing`, `active`, `past_due`, `canceled`, `unpaid`

## Celery Task Design

Use small tasks composed into pipelines. Each task should:

- Receive IDs, not large payloads.
- Load state from PostgreSQL.
- Verify current status before processing.
- Update job progress.
- Be idempotent where possible.
- Use provider timeouts.
- Retry transient failures.
- Mark durable failures clearly.

Avatar pipeline:

```text
create_avatar_pipeline
  -> create_elevenlabs_voice
  -> create_heygen_avatar
  -> mark_avatar_ready
```

Video pipeline:

```text
generate_video_pipeline
  -> generate_script_if_needed
  -> reserve_or_check_credits
  -> generate_voice_audio
  -> upload_audio_to_s3
  -> create_heygen_video
  -> poll_heygen_video
  -> download_final_video
  -> upload_final_video_to_s3
  -> finalize_credit_deduction
  -> mark_video_done
```

Maintenance tasks:

- Reconcile stuck jobs.
- Reconcile provider statuses.
- Reconcile Stripe subscriptions.
- Clean orphaned uploads.
- Dispatch webhooks.

## Error-Handling Strategy

- Use typed application exceptions.
- Return consistent error shape:

```json
{
  "error": {
    "code": "INSUFFICIENT_CREDITS",
    "message": "You do not have enough credits for this action.",
    "request_id": "..."
  }
}
```

- Hide raw provider errors from users.
- Store raw provider error metadata only in internal logs or sanitized job metadata.
- Mark resource status as `failed` only after retries are exhausted or the failure is non-retryable.
- Use `409 Conflict` for invalid lifecycle transitions.
- Use `403 Forbidden` for cross-user resource access.
- Use `429 Too Many Requests` for rate limits.

## Retry Strategy

- Retry network timeouts, `429`, and `5xx` provider responses.
- Do not retry validation failures, insufficient credits, unauthorized access, or malformed input.
- Use exponential backoff with jitter.
- Keep max retries provider-specific:
  - OpenAI script generation: 3 retries.
  - ElevenLabs voice generation: 3 retries.
  - HeyGen creation: 3 retries.
  - HeyGen polling: continue until configured timeout.
  - S3 upload/download: 3 retries.
- Use idempotency keys for user-triggered generation requests.
- Persist attempts in `jobs.attempts`.

## Logging Strategy

- Use structured JSON logs in production.
- Include `request_id`, `user_id`, `job_id`, `resource_type`, `resource_id`, and provider name where applicable.
- Never log secrets, passwords, JWTs, signed URLs, or raw payment data.
- Log lifecycle events:
  - Auth success/failure without password data.
  - Upload started/completed.
  - Validation passed/failed.
  - Provider job submitted.
  - Provider polling status.
  - Credit transaction created.
  - Stripe event processed.
  - Job failed or retried.

## Credit Deduction Strategy

Use a credit transaction ledger instead of only mutating `users.credits_balance`.

Recommended approach:

- Estimate credits before queuing a video.
- Require sufficient balance or active plan allowance before queueing.
- Reserve credits when generation starts if reservation support is implemented.
- Deduct final credits when final video generation succeeds.
- If a provider charges even on failure, record the provider cost policy and deduct only for failures that actually consume paid provider resources.
- Avatar training should deduct when provider training request is successfully accepted.
- Use database transactions and row locks around balance updates.
- Every credit change must create a `credit_transactions` row.

Suggested costs:

- 1 minute voice = 1 credit.
- Standard video = 3 to 10 credits depending on length/resolution.
- Avatar training = 30 credits initially.
- Credit pack: EUR 10 = 50 credits.
- Credit pack: EUR 25 = 150 credits.

## Stripe Webhook Strategy

- Stripe webhook endpoint receives raw request body.
- Verify `STRIPE_WEBHOOK_SECRET`.
- Store event in `billing_events` before processing.
- Use `stripe_event_id` unique constraint for idempotency.
- Process webhook asynchronously after initial verification where possible.
- Map Stripe price IDs to internal plan codes server-side.
- Handle key events:
  - `checkout.session.completed`
  - `customer.subscription.created`
  - `customer.subscription.updated`
  - `customer.subscription.deleted`
  - `invoice.paid`
  - `invoice.payment_failed`
  - `payment_intent.succeeded`
- Update subscription state and credits inside database transactions.
- Reconcile subscription state periodically from Stripe.

## S3 File Organization Strategy

All objects are private by default.

```text
user/{user_id}/datasets/{dataset_id}/video/original.{ext}
user/{user_id}/datasets/{dataset_id}/audio/original.{ext}
user/{user_id}/avatars/{avatar_id}/provider-input/
user/{user_id}/audio/{video_id}/voice.{ext}
user/{user_id}/videos/{video_id}/final.{ext}
user/{user_id}/videos/{video_id}/thumbnail.{ext}
```

Rules:

- Never accept a full S3 key from the client.
- Generate keys server-side.
- Use signed URLs for upload and download.
- Keep signed URLs short-lived.
- Add lifecycle policy for abandoned uploads.
- Optionally replicate final assets if enterprise customers need higher durability.

## Dataset Validation Strategy

Video checks:

- Minimum 1080p resolution.
- Recommended duration: 20 to 40 minutes.
- Duration and resolution via FFmpeg.
- Face detection via OpenCV.
- Front-facing face presence in sampled frames.
- Basic lighting checks using frame brightness and contrast.
- Basic visual noise checks.
- Reject if face is missing in too many sampled frames.

Audio checks:

- Duration: 10 to 30 minutes.
- Check volume/RMS levels.
- Estimate noise floor.
- Detect clipping.
- Detect long silence ratio.
- Optional echo/noise checks using audio features.

Validation output:

```json
{
  "status": "invalid",
  "message": "Your dataset does not meet the required criteria.",
  "checks": [
    { "code": "VIDEO_RESOLUTION_TOO_LOW", "passed": false },
    { "code": "AUDIO_TOO_SHORT", "passed": false }
  ]
}
```

## Testing Strategy

Backend:

- Unit tests for services and repositories.
- API tests for all routes.
- Auth and ownership tests.
- Celery task tests with eager mode.
- Integration tests for PostgreSQL and Redis.
- Provider client tests using mocked responses.
- Stripe webhook tests with signature verification.

Frontend:

- Component tests for forms, tables, status badges, and error states.
- Route tests for protected pages.
- API client tests.
- End-to-end tests for signup, clone creation, video generation, history, and billing flows using mocked provider APIs.

Load and reliability:

- Upload flow load test.
- Polling endpoint load test.
- Worker throughput test.
- Stuck job recovery test.
- Backup restore test.

## Deployment Strategy

Initial production deployment without Kubernetes:

- Frontend on Vercel, Netlify, or container platform.
- FastAPI API as a container service.
- Celery workers as separate container services.
- Managed PostgreSQL.
- Managed Redis.
- S3 bucket for media.
- Secret manager for environment variables.
- CI/CD pipeline builds images, runs tests, runs migrations, deploys services.

Release process:

1. Run tests and static checks.
2. Build backend and frontend.
3. Apply database migrations.
4. Deploy API.
5. Deploy workers.
6. Deploy frontend.
7. Run smoke tests.
8. Monitor logs, errors, and queue depth.

Rollback process:

- Keep previous container image.
- Avoid destructive migrations without expand-contract strategy.
- Roll back app image first.
- Restore database only for severe data corruption events.

## Production Readiness Checklist

- Authentication uses bcrypt and expiring tokens.
- HTTPS is enforced.
- CORS is restricted.
- Every protected route verifies authenticated user.
- Every resource query is scoped by `user_id`.
- Stripe webhook signatures are verified.
- Stripe events are idempotent.
- Credits are updated through a ledger.
- S3 objects are private.
- Signed URLs expire quickly.
- Upload size and MIME type are validated.
- Dataset validation rejects bad inputs with the required message.
- Celery jobs are persisted in PostgreSQL.
- Failed jobs have safe user-facing errors.
- Provider API calls use timeouts and retries.
- Rate limits are enforced by plan.
- Logs are structured and omit secrets.
- Error tracking is enabled.
- Database migrations are automated.
- Backups are enabled and restore-tested.
- Workers can be scaled independently.
- Dashboard shows credits, plan, avatars, videos, jobs, and history.
- End-to-end signup to final video generation passes in staging.
- Billing checkout and webhook flows pass in Stripe test mode.
- Operational runbooks exist for provider outage, failed jobs, billing issues, and database restore.
