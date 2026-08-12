# Rollback Runbook

1. Stop new deploy traffic at the hosting provider.
2. Roll backend and frontend code back to the previous release artifact.
3. Restart API and worker processes.
4. Verify `/api/v1/ready` and `/api/v1/startup-checks`.
5. Confirm Stripe webhooks are still delivering.
6. If a database migration caused data loss or incompatible schema changes, restore from the latest managed database backup or point-in-time recovery target.
7. For paywall, trial, or entitlement changes, follow `docs/runbooks/onboarding-paywall-trial.md` before reopening checkout traffic.

Do not run Alembic downgrade automatically in production unless the downgrade has been tested against a restored backup.
