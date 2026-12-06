# Render Blueprint deployment

This repository is deployed using the root `render.yaml` Blueprint.

## Required environment variables

- `DATABASE_URL` — Supabase PostgreSQL connection string (required).
- `JWT_SECRET` — long random signing secret.
- `ADMIN_EMAIL` — owner/admin email for first registration.
- `PAYSTACK_SECRET_KEY` — Paystack secret key.
- `PAYSTACK_PUBLIC_KEY` — matching public key.
- `PAYSTACK_MODE` — `test` first, then `live`.
- `PAYMENTS_ENABLED` — bootstrap default; runtime payments must also be enabled in Admin settings.
- `CORS_ORIGINS` — exact deployed origin.

`DATABASE_URL` is intentionally `sync: false` in the Blueprint. Supply it in Render's environment settings; never commit it.

## Supabase

Run the initial schema SQL for a new database. If the old v2.1.2 schema has already been applied, run migration `002_correct_pay_per_round_price.sql` to correct the ₦100/100-kobo seed error without overwriting a price already changed by an admin.

## Paystack

Set test keys first and configure `https://YOUR_DOMAIN/api/payments/webhook` for `charge.success`. Only enable payments after testing the full flow.

## History cleanup

Enable `pg_cron` in Supabase Database > Extensions and run `supabase/cleanup_cron.sql`. Verify the scheduled job in `cron.job`. Without this step, 48-hour expiry timestamps are recorded but deletion is not automatic.
