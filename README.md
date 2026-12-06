# Mines Research v2.1.2 — Pay Per Round

## Business model

| Item | Detail |
|------|--------|
| Free | 1 prediction per eligible new account (admin-configurable) |
| Paid | **₦100 per prediction** (admin-configurable) |
| Rule | **One successful payment unlocks exactly one prediction** |
| Unlock | After server-side Paystack verify or signed webhook (never frontend-only) |

No daily subscription. No ₦10,000 access window. Each additional prediction requires a new payment.

## Auth

Custom JWT (not Supabase Auth). Supabase is the **Postgres database**.

## Required env (Render)

```
DATABASE_URL=postgresql://…          # Supabase
JWT_SECRET=…
ADMIN_EMAIL=…
PAYSTACK_SECRET_KEY=sk_test_…
PAYSTACK_PUBLIC_KEY=pk_test_…
PAYSTACK_MODE=test
PAYMENTS_ENABLED=false               # or enable in Admin
CORS_ORIGINS=https://your-app.onrender.com
```

## Setup

1. Run `supabase/migrations/001_initial_schema.sql`
2. Set `DATABASE_URL` on Render to Supabase
3. Webhook: `https://YOUR_DOMAIN/api/payments/webhook` → `charge.success`
4. Register with `ADMIN_EMAIL`
5. Optional cleanup: `SELECT * FROM cleanup_expired_predictions();` on a schedule

## Honesty

Predictions are experimental research suggestions. Results are not guaranteed. Users play independently with their own funds.


## Render database configuration (important)

The application now selects SQLAlchemy pool options by database dialect, so SQLite will no longer crash at startup with `pool_size` / `max_overflow` errors. However, for a real production deployment, set the Render environment variable `DATABASE_URL` to your Supabase PostgreSQL connection string. If Render still has a SQLite URL saved from an earlier Blueprint deployment, the app will use SQLite until you replace that environment variable. Do not put database credentials in source control. After changing `DATABASE_URL`, redeploy the service.
