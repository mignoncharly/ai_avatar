# Backup And Restore Runbook

Database:

1. Enable automated backups and point-in-time recovery on managed PostgreSQL.
2. Before every release, record the latest restore point.
3. Test restore into an isolated staging database monthly.
4. Run `scripts/run-migrations.*` against restored staging to verify forward compatibility.

Object storage:

1. Keep the Supabase Storage bucket private.
2. Enable lifecycle rules for temporary upload prefixes.
3. Enable object versioning if compliance or customer recovery requires it.
4. Validate signed download behavior after restoring database records.

Redis:

Redis is used for Celery broker/result backend and rate limiting. Treat Redis as recoverable queue/cache state unless the provider is configured for persistence.
