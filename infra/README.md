# Infrastructure Notes

This project intentionally keeps Phase 8 provider-neutral and does not add Docker or Kubernetes assets.

Recommended managed services:

- PostgreSQL: private networking, automated backups, point-in-time recovery, connection pooling.
- Redis: private networking, eviction policy set for cache/rate-limit workloads, persistence disabled unless required by the provider.
- Object storage: private S3 bucket, lifecycle policy for temporary uploads, CORS restricted to `FRONTEND_URL`.
- Backend: run FastAPI behind HTTPS with `APP_ENV=production`, `LOG_FORMAT=json`, and `/api/v1/ready` as readiness probe.
- Workers: run queue-specific Celery processes with `scripts/start-worker.sh` or `scripts/start-worker.ps1`.
- Frontend: run `npm run build` and serve through a managed CDN with immutable caching for `/_next/static`.

HTTPS edge requirements:

- Keep HSTS at the edge: `Strict-Transport-Security: max-age=31536000; includeSubDomains`.
- Preserve app-provided `Content-Security-Policy-Report-Only` or `Content-Security-Policy` headers.
- Route CSP reports to `/api/v1/security/csp-report`.
- Keep camera and microphone permissions restricted to onboarding, phone capture, and dashboard clone capture pages.
- Restrict `/api/v1/metrics`, `/api/v1/internal/*`, and detailed startup checks to VPN/private monitoring IP ranges before traffic reaches the app.
- Do not expose `/api/v1/metrics` unless `METRICS_ENABLED=true`, `METRICS_TOKEN` is set, and `INTERNAL_ALLOWED_CIDRS` matches the monitoring network.
- `infra/nginx-security-locations.conf` contains example Nginx `allow`/`deny` blocks for these paths.

Required release order:

1. Deploy backend package with new code.
2. Run `scripts/run-migrations.*` once against the production database.
3. Start API process.
4. Start queue-specific workers.
5. Deploy frontend build.
6. Verify `/api/v1/ready`, `/api/v1/startup-checks`, Stripe webhook delivery, and an end-to-end staging generation.
7. Review CSP report-only logs before changing `CSP_REPORT_ONLY=false`.

Rollback rule: roll application code back first. Database downgrade is not automatic; use a restore point if a migration must be reversed.
