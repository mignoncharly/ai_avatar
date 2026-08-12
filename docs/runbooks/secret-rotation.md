# Secret Rotation Runbook

Use this runbook whenever a real `.env` file, deployment note, terminal log, artifact, or repository snapshot may have exposed secrets.

## Rotate Immediately

- `JWT_SECRET_KEY`
- `WEBHOOK_SECRET_ENCRYPTION_KEY`
- `SUPABASE_SERVICE_ROLE_KEY`
- Redis credentials in `REDIS_URL`
- PostgreSQL credentials in `DATABASE_URL`
- `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`
- `OPENAI_API_KEY`
- `ELEVENLABS_API_KEY`
- `HEYGEN_API_KEY`
- `METRICS_TOKEN`
- `INTERNAL_API_TOKEN`
- Any API tokens used by deployment, monitoring, backups, or CI

## Production Storage

Store production runtime secrets in a managed secret store. For a single-server deployment, use:

```bash
/etc/ai-avatar-pipeline/backend.env
```

Set ownership and permissions so only the service user and root can read it:

```bash
sudo chown root:ai-avatar-pipeline /etc/ai-avatar-pipeline/backend.env
sudo chmod 0640 /etc/ai-avatar-pipeline/backend.env
```

Do not keep production `.env`, `.env.prod`, `.env.local`, copied deployment notes, or provider credential exports in the repository workspace.

## Rotation Order

1. Generate new values in each provider dashboard or secret manager.
2. Update `/etc/ai-avatar-pipeline/backend.env` or the managed secret store.
3. Restart API and worker processes.
4. Run startup checks and a staging smoke test.
5. Revoke old provider keys after the new deployment is confirmed healthy.
6. Run `python scripts/secret-scan.py` before the next release.

JWT and webhook encryption key rotation can invalidate sessions or prevent decrypting existing outbound webhook secrets unless a key-ring migration is implemented. Plan a user session reset and recreate outbound webhooks after rotating those keys.
