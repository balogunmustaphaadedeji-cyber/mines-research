# Mines Research v2.1.3 — test and deployment notes

This file describes the pay-per-round code in this ZIP. It intentionally does not reuse the obsolete v2.1.1 daily-subscription test claims.

## Current business model

- One free prediction per eligible account by default.
- ₦100 per additional prediction by default.
- One verified payment unlocks one prediction.
- 48-hour prediction/review retention by default.
- No daily subscription.

## Automated coverage in this repository

- Pay-per-round entitlement summary (free allowance and unused payment credits).
- Prediction engine and hash/board-engine unit tests.
- Paystack success payload validation for reference, amount, currency, status, user metadata, and payment metadata.
- Paystack webhook HMAC signature verification.

Run `pytest -q` from the repository root.

Latest local run after these updates: **26 passed**.

## Production behavior and manual verification still required

The automated local suite does not establish that the production environment is configured correctly. Before accepting real payments, verify:

1. Supabase schema is applied and Render `DATABASE_URL` points to that database.
2. The configured amount shown to users is ₦100 (10,000 kobo), or the admin-selected amount.
3. Paystack test keys are configured and payment is enabled in Admin settings.
4. Paystack webhook is configured at `/api/payments/webhook` for `charge.success`.
5. One test payment creates one unused credit and one prediction consumes exactly that credit.
6. A second prediction requires another payment after the free allowance and credits are exhausted.
7. A repeated webhook does not create another credit.
8. Incorrect amount, currency, reference, or customer metadata does not unlock a credit.
9. Two simultaneous prediction requests cannot consume the same free allowance/payment credit. The PostgreSQL row locks are designed for this; test against the deployed PostgreSQL database.
10. Supabase `pg_cron` is enabled and `supabase/cleanup_cron.sql` has been applied if automatic cleanup is required.

## Known limitations

- Custom JWT authentication is used; Supabase Auth is not implemented.
- Screenshot evidence is a URL field only; secure Supabase Storage uploads are not implemented.
- Automatic cleanup is not active until the Supabase cron setup is applied and verified.
- Prediction algorithms remain experimental and unverified. User-submitted round reviews are not independently verified by default.
- Live Paystack and full browser end-to-end tests have not been run in this environment.
