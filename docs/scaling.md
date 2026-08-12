# Scaling Workers

Phase 9 separates work by queue so slow provider jobs do not block billing, auth, or maintenance work.

Queues:

- `default`: validation and general tasks.
- `avatar`: avatar orchestration.
- `voice`: reserved for future voice-only extraction.
- `video`: long video generation and provider polling.
- `billing`: Stripe and credit reconciliation.
- `maintenance`: stuck-job reconciliation and cleanup.
- `webhooks`: outbound webhook delivery and retry.

Start queue-specific workers with:

```bash
scripts/start-worker.sh video
```

or:

```powershell
scripts\start-worker.ps1 -Queue video
```

Provider throttles are configured with:

- `OPENAI_RATE_LIMIT_PER_MINUTE`
- `ELEVENLABS_RATE_LIMIT_PER_MINUTE`
- `HEYGEN_RATE_LIMIT_PER_MINUTE`

Internal observability:

- `GET /api/v1/internal/queues`
- `GET /api/v1/internal/provider-health`

These endpoints require `X-Internal-Token` and should only be reachable on private networks or admin-only routing.
