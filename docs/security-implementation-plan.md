# Security and Production Hardening Implementation Plan

Date: 2026-04-28

This plan covers the current FastAPI, Next.js, Celery, Stripe, Supabase, and provider-worker implementation. It prioritizes fixes that block safe public production use.

## Current Verdict

The app is functionally online, but it should not be treated as fully production-hardened until the P0 and P1 work below is complete.

## P0 - Must Fix Before Paid Public Launch

### 1. Replace backend-proxied uploads with direct Supabase uploads

Problem:
- `PUT /api/v1/storage/uploads/{token}` reads the entire request body into FastAPI memory before forwarding to Supabase.
- Signed upload limits allow very large files: 8 GB video, 2 GB audio, 500 MB consent video.

Implementation:
- Replace backend upload proxy URLs with Supabase-native signed upload URLs or resumable uploads.
- Keep backend responsible for issuing short-lived upload grants and expected object keys.
- Add per-user daily upload byte quotas and per-file limits aligned with real provider requirements.
- Lower Nginx `client_max_body_size` for API once uploads bypass FastAPI.
- Add object existence/size/content-type verification after upload completion.

Tests:
- Upload URL cannot be used for a different user/key.
- Completion fails if object missing, too large, or wrong content type.
- API process memory does not grow with large uploads.

### 2. Move auth away from localStorage bearer tokens

Problem:
- `frontend/lib/auth.ts` stores access tokens in `localStorage`.
- Any XSS would expose account tokens.
- There is no refresh-token, revocation, device/session list, or logout invalidation.

Implementation:
- Issue short-lived access tokens in `HttpOnly; Secure; SameSite=Lax` cookies.
- Add refresh sessions stored server-side with token rotation and revocation.
- Add CSRF protection for cookie-authenticated unsafe methods.
- Add server-side logout that revokes the active refresh session.
- Keep bearer-token auth only for API keys/public API, not browser sessions.

Tests:
- Browser session survives reload without localStorage token.
- CSRF token required for POST/PATCH/DELETE.
- Logout revokes refresh session.
- Stolen old refresh token cannot be reused after rotation.

### 3. Fix outbound webhook SSRF risk

Status: Implemented on 2026-04-29.

Problem:
- Users can configure arbitrary webhook URLs.
- Workers call those URLs with `httpx.post` without blocking private, localhost, link-local, reserved, or metadata IP ranges.

Implementation:
- Require HTTPS webhook target URLs.
- Resolve DNS before dispatch and reject private/reserved/link-local/loopback/multicast IPs.
- Re-resolve or pin IP before connection to reduce DNS rebinding risk.
- Block redirects, or validate every redirect target.
- Add timeout, max response size, and per-user delivery rate limits.
- Consider admin-controlled allowlists for high-risk deployments.

Tests:
- `http://`, `localhost`, `127.0.0.1`, `::1`, `169.254.169.254`, RFC1918, and internal domains are rejected.
- Redirect to private IP is rejected.
- Valid HTTPS public endpoint succeeds.

### 4. Fix outbound webhook signing secrets

Status: Implemented on 2026-04-29.

Problem:
- The app stores only `sha256(secret)` but dispatch signs with that hash as the HMAC key.
- Customers receive the original `whsec_...`; signatures generated with the hash will not verify against the original secret.

Implementation:
- Store webhook signing secret encrypted at rest, not just hashed.
- Use the original secret material as the HMAC key when dispatching.
- Keep a separate hash/fingerprint for display and audit.
- Add secret rotation support per webhook.

Tests:
- Customer verification using the original secret succeeds.
- Old and new secrets can both verify during rotation window.
- Stored plaintext is never returned by list endpoints.

## P1 - High Priority Production Hardening

### 5. Rotate secrets and remove real env files from repo/workspace

Status: Repository/workspace hardening implemented on 2026-04-29. External provider secret rotation remains an operational task.

Problem:
- Real `.env` files exist in the workspace, including backend production-style secrets.
- Deployment notes explicitly call for rotating all development/deployment secrets.

Implementation:
- Rotate JWT, Supabase service role, Redis, Stripe, OpenAI, ElevenLabs, HeyGen, metrics, and internal tokens.
- Move production secrets into `/etc/ai-avatar-pipeline/backend.env` or a secret manager only.
- Keep only redacted templates in the repo.
- Add secret scanning to CI and pre-commit.

Tests:
- Secret scanner passes.
- App boots from server-managed env.

### 6. Add strict CSP and finish browser security headers

Status: Report-only CSP rollout implemented on 2026-04-29. Enforcement should be enabled after report burn-in confirms no production flow violations.

Problem:
- Backend/Nginx set basic headers but no Content-Security-Policy.
- Camera/microphone permissions need page-aware handling.

Implementation:
- Start with `Content-Security-Policy-Report-Only`, then enforce.
- Include `default-src 'self'`, `frame-ancestors 'none'`, tight `connect-src` for API/Supabase/Stripe/provider needs, and explicit `media-src blob:`.
- Keep HSTS at Nginx.
- Keep camera/microphone permissions only for capture/onboarding pages.

Tests:
- Login, onboarding camera capture, upload, Stripe checkout, and video preview work under CSP.
- CSP reports are collected.

### 7. Harden metrics, startup checks, and internal endpoints

Status: Implemented on 2026-04-29.

Problem:
- `/api/v1/metrics` is enabled by default if `METRICS_ENABLED=true`; if no token is set, it is public.
- `/startup-checks` exposes configuration readiness detail publicly.
- Internal endpoints rely on token but should also be network-restricted.

Implementation:
- Set `METRICS_ENABLED=false` by default in production unless explicitly enabled.
- Require `METRICS_TOKEN` when metrics are enabled.
- Restrict `/metrics`, `/startup-checks`, and `/internal/*` at Nginx by IP/VPN.
- Return less detailed startup info publicly; keep detailed checks for admin-only path.

Tests:
- Anonymous public requests cannot access metrics/startup/internal details.
- Monitoring can still scrape via protected path.

### 8. Add per-API-key rate limits and usage accounting

Status: Implemented on 2026-04-29.

Problem:
- `/api/v1/public/scripts/generate` authenticates API keys but has no per-key quota or usage ledger.
- API key auth only checks `user.plan == "pro"`.

Implementation:
- Add Redis key limits per API key ID and per owning user.
- Record API-key usage events.
- Add monthly quota config per plan.
- Add last-used timestamp and key prefix/fingerprint.

Tests:
- One API key cannot exceed configured RPM.
- Disabled/deleted keys fail.
- Usage is visible in audit/ledger.

### 9. Upgrade and audit dependencies

Status: Implemented on 2026-04-29.

Problem:
- Existing notes identify vulnerable backend dependencies.

Implementation:
- Upgrade FastAPI/Starlette, requests, python-dotenv, pip tooling within compatibility bounds.
- Add `pip-audit` to release checks.
- Keep `npm audit` in frontend release checks.

Tests:
- Full backend test suite passes.
- Frontend lint/typecheck/build pass.
- `pip-audit` and `npm audit` pass or have documented exceptions.

## P2 - Product, Billing, and Abuse Controls

### 10. Make trial entitlement durable

Status: Implemented on 2026-04-29.

Problem:
- Current trial eligibility is inferred from `plan`, `subscription_status`, and `stripe_customer_id`.
- There is no explicit `trial_started_at`, `trial_ends_at`, or `trial_used_at`.

Implementation:
- Add user billing entitlement fields or a separate `subscriptions` table.
- Persist `trial_started_at`, `trial_ends_at`, provider subscription ID, and current entitlement.
- Gate paywalled features by entitlement, not only string status.

Tests:
- User cannot obtain a second trial after cancellation.
- Trial expires cleanly.
- Webhook reconciliation repairs entitlement state.

### 11. Enforce paywall and plan limits server-side

Status: Implemented on 2026-04-29.

Problem:
- The onboarding paywall is frontend-enforced after avatar creation.
- Backend avatar creation currently does not enforce subscription status or avatar plan limits.

Implementation:
- Add backend entitlement checks to avatar creation, video generation, API key creation, teams, and brand/pro features.
- Use `ensure_plan_allows_avatar` and `ensure_plan_allows_video` consistently.
- Decide whether free users can create an avatar before payment; encode that rule server-side.

Tests:
- Free users cannot bypass paywall by calling APIs directly.
- Trialing users can create within limits.
- Expired/canceled users receive clear 402/403 responses.

### 12. Strengthen password and account protections

Status: Implemented on 2026-04-29.

Problem:
- Password policy is only length-based.
- No email verification, password reset, MFA, device/session management, or lockout.

Implementation:
- Add zxcvbn-style strength checks and common-password blocking.
- Add email verification before paid actions or provider-heavy actions.
- Add password reset with single-use expiring tokens.
- Add account lock/slowdown for repeated failed login attempts.
- Add optional MFA for admin/team owner accounts.

Tests:
- Weak/common passwords fail.
- Reset tokens are single-use and expire.
- Brute-force simulation hits lockout/slowdown.

### 13. Improve provider and job idempotency

Status: Implemented on 2026-04-29.

Problem:
- Provider calls can be retried after partial success.
- Voice/avatar/video provider resource IDs are stored, but retries can still duplicate expensive provider resources.

Implementation:
- Persist provider operation states before each external call.
- Use idempotency keys where providers support them.
- Before retrying, resume from existing `voice_id`, `avatar_id`, `video_id`, or stored artifact.
- Add cleanup jobs for abandoned provider resources.

Tests:
- Worker retry after voice creation does not create another voice.
- Worker retry after HeyGen submission does not double-submit.
- Stuck job reconciliation resumes or marks failed predictably.

### 14. Sanitize provider and storage errors

Status: Implemented on 2026-04-29.

Problem:
- Supabase storage errors may include bucket/object/provider details in client-visible messages.
- Some worker failure reasons may expose internal provider details.

Implementation:
- Log raw provider/storage errors server-side with request/job ID.
- Return generic client-safe messages.
- Store detailed failure reason only in admin/debug fields or redacted form.

Tests:
- Client responses never include service-role data, bucket internals, signed URLs, or provider raw payloads.

## P3 - Reliability and Process

### 15. Complete webhook delivery persistence

Status: Implemented on 2026-04-29.

Implementation:
- Add `webhook_deliveries` table with attempt count, status, response code, next retry time, and dead-letter reason.
- Dispatch from persisted delivery rows.
- Expose delivery history in dashboard.

### 16. Add release gates

Status: Implemented on 2026-04-29.

Implementation:
- Release script must run backend tests, frontend lint/typecheck/test/build, migration check, secret scan, dependency audit, and smoke tests.
- Add a staging smoke test for signup -> onboarding -> checkout redirect -> webhook simulation -> video generation with mocked providers.

### 17. Add operational dashboards and alerts

Status: Implemented on 2026-04-29.

Implementation:
- Alerts for API 5xx rate, worker crash loops, queue depth, provider throttling, failed jobs, Stripe webhook failures, storage upload failures, and Redis/database readiness.
- Log correlation using request ID and job ID.

### 18. Clean documentation drift

Status: Implemented on 2026-04-29.

Implementation:
- Update deployment docs to use `./.venv/bin/python` worker command.
- Remove obsolete references to Basic Auth.
- Document the onboarding/paywall/trial flow and rollback steps.

## Suggested Execution Order

1. Direct-to-Supabase uploads.
2. Cookie auth with CSRF and server sessions.
3. Webhook SSRF protection and signing-secret fix.
4. Secret rotation and secret scanning.
5. CSP/security headers and protected observability.
6. Backend entitlement/paywall enforcement.
7. Durable trial/subscription model.
8. API-key quotas and public API usage accounting.
9. Dependency upgrades and release gates.
10. Worker idempotency and webhook delivery persistence.
