# Onboarding, Paywall, Trial, and Rollback Flow

## Normal Flow

1. A user signs up and verifies email.
2. Free users can upload datasets but cannot create avatars, videos, API keys, or teams server-side.
3. Checkout creates a Stripe subscription session for `starter`, `creator`, or `pro`.
4. First-time eligible users receive a Stripe trial. The backend persists `trial_started_at`, `trial_ends_at`, `trial_used_at`, and `stripe_subscription_id`.
5. Stripe webhooks update durable entitlement state and apply plan credits once.
6. Trialing and active users can create avatars/videos within plan limits.
7. Expired or canceled users are reconciled back to `free` and receive `402 SUBSCRIPTION_REQUIRED` for paid actions.

## Operational Checks

- `GET /api/v1/billing/summary` should show the current durable entitlement.
- `trial_eligible` must become `false` after a trial checkout or after cancellation.
- Avatar/video/API-key/team APIs must reject direct free-user calls.
- Staging smoke test: `cd backend && python -m pytest tests/test_staging_smoke.py -p no:cacheprovider`.

## Rollback Steps

1. Stop or pause deploy traffic.
2. Roll backend and frontend code back together; entitlement checks span both client and API behavior.
3. Keep database migrations in place unless a downgrade has been tested against a restored backup.
4. Verify Stripe webhook delivery before reopening checkout traffic.
5. Run `GET /api/v1/billing/summary` for a trialing, active, canceled, and free staging user.
6. If entitlement state is wrong after rollback, replay Stripe webhooks from the Stripe dashboard rather than editing user rows manually.
7. Re-run the staging smoke test before resuming production traffic.
