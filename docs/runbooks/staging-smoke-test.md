# Staging Smoke Test

Run the automated mocked smoke test before every release:

```bash
cd backend
python -m pytest tests/test_staging_smoke.py -p no:cacheprovider
```

Run this live staging checklist after every staging deployment:

1. Confirm `/api/v1/health`, `/api/v1/ready`, and `/api/v1/startup-checks`.
2. Sign up with a staging-only email.
3. Complete Stripe test-mode subscription checkout.
4. Deliver a Stripe test webhook and confirm billing summary changes.
5. Create a dataset and upload sample media.
6. Queue validation and confirm job status changes.
7. Create an avatar clone with staging provider credentials.
8. Generate a short video from a script.
9. Preview and download the completed video from History.
10. Confirm logs include request IDs and JSON fields in production mode.
