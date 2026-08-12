# Stripe Webhook Runbook

1. Configure Stripe endpoint to `https://your-api-domain/api/v1/billing/webhook/stripe`.
2. Store the signing secret in `STRIPE_WEBHOOK_SECRET`.
3. Send a test `checkout.session.completed` event.
4. Confirm `/api/v1/billing/summary` changes for the target user.
5. Re-send the same event and confirm it is marked duplicate.
6. Check audit logs for `billing.webhook.stripe`.

Webhook failures should be investigated with the request ID from the API error response and Stripe delivery logs.
