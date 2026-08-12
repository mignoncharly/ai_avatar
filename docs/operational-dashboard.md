# Operational Dashboard and Alerts

Use `/api/v1/metrics` with `METRICS_ENABLED=true`, `METRICS_TOKEN`, and `INTERNAL_ALLOWED_CIDRS`.
Import `infra/prometheus-alerts.yml` into Prometheus or an equivalent managed alerting service.

## Dashboard Panels

- API 5xx rate: `sum(rate(ai_avatar_pipeline_responses_total{status_code=~"5.."}[5m]))`
- Request volume by route: `sum by (method, path) (rate(ai_avatar_pipeline_requests_total[5m]))`
- Database readiness: `ai_avatar_pipeline_readiness_check{check="database"}`
- Redis readiness: `ai_avatar_pipeline_readiness_check{check="redis"}`
- Provider throttling: `sum by (provider) (increase(ai_avatar_pipeline_events_total{event="provider_throttled"}[1h]))`
- Failed jobs: `sum by (job_type, resource_type) (increase(ai_avatar_pipeline_events_total{event="job_failed"}[1h]))`
- Stripe webhook failures: `sum by (code) (increase(ai_avatar_pipeline_events_total{event="stripe_webhook_failure"}[1h]))`
- Storage failures: `sum by (status_code) (increase(ai_avatar_pipeline_events_total{event="storage_failure"}[1h]))`
- Email delivery failures: `sum by (provider, template) (increase(ai_avatar_pipeline_events_total{event="email_delivery_failure"}[1h]))`
- Email delivery volume: `sum by (provider, template) (increase(ai_avatar_pipeline_events_total{event="email_delivery_success"}[1h]))`
- Queue depth: `celery_queue_length` from the broker/Celery exporter.
- Worker crash loops: systemd unit state for `ai-avatar-worker@*` from node exporter.

## Log Correlation

API logs include `request_id`, method, path, status code, and duration.
Worker logs include `job_id`, `resource_id`, `resource_type`, and `task_name`.
When investigating a failed job, start with the job ID in `/api/v1/jobs`, then filter logs by `job_id`.

## Alert Routing

- Page immediately: API 5xx rate, Redis/database readiness failures, Stripe webhook failures, transactional email failures, worker crash loops.
- Triage during business hours: provider throttling, failed jobs, storage failures, high queue depth.
- Attach the current deployment `RELEASE_VERSION` to alert notifications; production JSON logs include it.
