# Mines Research v2.1.3 — Pay Per Round

## Business model

| Item | Detail |
|------|--------|
| Free | 1 prediction per eligible new account (admin-configurable) |
| Paid | **₦100 per prediction** by default (admin-configurable) |
| Rule | **One successful payment unlocks exactly one prediction** |
| Unlock | After server-side Paystack verification or a valid signed webhook |
| Retention | Prediction/review history defaults to 48 hours; payment and audit records are preserved |

There is no daily subscription. Every additional paid prediction requires a new payment.

## Authentication and database

The application currently uses custom JWT authentication (not Supabase Auth). Supabase is used as the PostgreSQL database. Keep the database connection string and all credentials server-side. The backend connects directly to PostgreSQL; do not expose the Supabase service-role key in the browser.

## Render Blueprint deployment

The root `render.yaml` defines the web service. In Render, set these environment variables:

- `DATABASE_URL`: Supabase PostgreSQL connection string (use the Supabase connection mode recommended for your deployment; use the pooler if required).
- `JWT_SECRET`: long, random secret (Render can generate this).
- `ADMIN_EMAIL`: the email address that should receive owner/admin rights on first registration.
- `PAYSTACK_SECRET_KEY`: Paystack test or live secret key.
- `PAYSTACK_PUBLIC_KEY`: corresponding public key.
- `PAYSTACK_MODE`: `test` or `live`.
- `PAYMENTS_ENABLED`: bootstrap default only; the runtime admin setting `payments_enabled` must also be enabled in the Admin dashboard.
- `CORS_ORIGINS`: exact public app origin, e.g. `https://your-service.onrender.com`.

Do not put secret values in `render.yaml`, GitHub, or frontend environment variables. `DATABASE_URL` is marked `sync: false` intentionally, so supply it in the Render Blueprint environment configuration.

## Database setup

1. Create a Supabase project.
2. Run `supabase/migrations/001_initial_schema.sql` in the Supabase SQL Editor for a fresh database.
3. If the original v2.1.2 migration was already applied, run `supabase/migrations/002_correct_pay_per_round_price.sql`. It corrects the original seed typo where ₦100 was represented as 100 kobo, while preserving a price already changed by an admin.
4. Set `DATABASE_URL` in Render.
5. Deploy and check `/api/health`.

**Important price units:** ₦100 = 10,000 kobo. The backend charges in kobo.

## Paystack setup

1. Start with Paystack test keys and set `PAYSTACK_MODE=test`.
2. Set `PAYSTACK_SECRET_KEY` and `PAYSTACK_PUBLIC_KEY` in Render.
3. Configure the Paystack webhook URL as `https://YOUR_DOMAIN/api/payments/webhook`.
4. Subscribe to the `charge.success` event.
5. Enable payments in the Admin settings only after credentials and webhook are configured.
6. Test a successful payment, failed payment, wrong amount/reference, duplicate webhook, and one-payment/one-prediction behavior before switching to live keys.

The backend checks the Paystack reference, amount, currency, status, and available metadata before granting a credit. Admin bank-transfer confirmation is separate and only applies to pending bank-transfer records.

## Automatic 48-hour history cleanup

Apply `supabase/cleanup_cron.sql` in the Supabase SQL Editor after enabling the `pg_cron` extension under Database > Extensions. This schedules hourly deletion of expired predictions and their review rows. Payment records, audit logs, and research `rounds` are not deleted.

Verify the job with:

```sql
SELECT jobid, schedule, command, active
FROM cron.job
WHERE jobname = 'mines-research-expired-history-cleanup';
```

If your Supabase plan/project does not support `pg_cron`, cleanup is not automatic until you configure an external scheduler to call the authenticated admin cleanup endpoint.

## Prediction transparency

Predictions are experimental research suggestions. No algorithm is represented as a verified way to know future mine positions. User-submitted results are not independently verified by default. The platform does not hold users' game stakes and does not guarantee wins or profits.

## Screenshot evidence

The current review model stores an optional screenshot URL only. It does not implement a secure file-upload service or private Supabase Storage bucket. Do not treat that field as a secure upload feature.

## Tests

Run:

```bash
pytest -q
```

This covers automated local tests only. It does not prove live Paystack, production Supabase, scheduled cron, or browser end-to-end behavior. Those require deployment-side verification.
