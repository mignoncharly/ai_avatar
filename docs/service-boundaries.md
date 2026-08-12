# Service Boundaries

The codebase remains a deployable monolith, but Phase 9 defines boundaries for future extraction.

Current boundaries:

- API service: FastAPI routes, auth, user-facing orchestration entry points.
- Worker service: Celery task execution by queue.
- Billing service: Stripe checkout, webhooks, credit ledger.
- Provider adapters: OpenAI, ElevenLabs, HeyGen, and storage interfaces.
- Reconciliation service: stuck-job and provider-state cleanup.

Extraction guidance:

- Keep queue payloads to IDs and non-secret metadata.
- Keep provider credentials in service runtime configuration, not job payloads.
- Use `job_events` as the user-facing timeline contract across service boundaries.
- Use internal auth for service-to-service routes and never expose `/api/v1/internal/*` publicly.
