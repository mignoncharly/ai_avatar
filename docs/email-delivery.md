# Email delivery

ItsMe uses separate systems for company inboxes and app-generated mail:

- Zoho Mail hosts human inboxes such as `hello@...`, `support@...`, and billing/support aliases.
- Brevo sends transactional app email and can later be used for marketing email.

Do not send app mail through a normal Zoho mailbox. Password resets, verification links, subscription notices, and avatar-ready notifications should be sent through Brevo so delivery logs, bounces, rate limits, and sender reputation are handled by a transactional provider.

## Domain setup

Configure the domain at the DNS host before enabling production delivery:

1. Add Zoho Mail MX records for human inboxes.
2. Add Zoho SPF/DKIM records for mailbox mail.
3. Add Brevo sender-domain DNS records for transactional mail.
4. Use one SPF TXT record per domain and merge mechanisms if Zoho and Brevo both send from the same root domain.
5. Enable DKIM for both Zoho and Brevo.
6. Publish DMARC in monitoring mode first, then tighten after clean reports.

Recommended sender split:

- `hello@your-domain` and `support@your-domain`: Zoho Mail.
- `no-reply@your-domain` or `notify@your-domain`: Brevo transactional sender.
- `security@your-domain`: monitored Zoho mailbox for account/security replies.

## Backend configuration

Production must set:

```env
EMAIL_DELIVERY_ENABLED=true
EMAIL_PROVIDER=brevo
EMAIL_FROM_ADDRESS=no-reply@your-domain
EMAIL_FROM_NAME=ItsMe
EMAIL_REPLY_TO_ADDRESS=support@your-domain
EMAIL_SECURITY_CONTACT=security@your-domain
BREVO_API_KEY=...
BREVO_API_URL=https://api.brevo.com/v3/smtp/email
```

Store `BREVO_API_KEY` only in the server-managed environment file or secret manager. Do not commit it, expose it to the frontend, or reuse a personal Brevo key.

## Security behavior

- Email verification and password reset tokens are created and validated by the backend.
- Brevo receives only the rendered email and single-use frontend link.
- Production API responses never return reset or verification tokens.
- Password reset requests keep the same generic `202 Accepted` response whether or not the email exists.
- Delivery failures are logged and emitted as Prometheus events, without logging raw tokens.
- Production startup checks fail if Brevo delivery is not configured.

## Monitoring

Watch:

- `ai_avatar_pipeline_events_total{event="email_delivery_success",provider="brevo"}`
- `ai_avatar_pipeline_events_total{event="email_delivery_failure",provider="brevo"}`
- Brevo dashboard bounces, blocks, complaints, and sender-domain validation.

Alert on any sustained email failures. Password reset and verification email delivery are account access dependencies.
