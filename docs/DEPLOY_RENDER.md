# Deploy on Render

## 1. Supabase

1. Create project at supabase.com.
2. Run `supabase/migrations/001_initial_schema.sql` in the SQL editor.
3. Copy the **URI** connection string (pooler recommended):
   `postgresql://postgres.[ref]:[password]@aws-0-….pooler.supabase.com:6543/postgres`
4. Optionally enable `pg_cron` and schedule:
   `SELECT cron.schedule('cleanup-expired-preds', '15 * * * *', $$SELECT * FROM cleanup_expired_predictions()$$);`

## 2. Render Web Service

- **Runtime**: Python 3
- **Build command**: `./build.sh`
- **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health check path**: `/api/health`

### Environment

```
JWT_SECRET=<long random>
ADMIN_EMAIL=your@email.com
DATABASE_URL=postgresql://...
PAYSTACK_SECRET_KEY=sk_test_...
PAYSTACK_PUBLIC_KEY=pk_test_...
PAYSTACK_MODE=test
PAYMENTS_ENABLED=false
CORS_ORIGINS=https://your-app.onrender.com
```

Set `PAYMENTS_ENABLED=true` (or enable in Admin Settings) only after webhook is configured.

## 3. Paystack webhook

URL: `https://your-app.onrender.com/api/payments/webhook`  
Events: `charge.success`

## 4. Scheduled cleanup (alternative to pg_cron)

Use Render Cron Job or an external scheduler:

```
POST https://your-app.onrender.com/api/admin/cleanup-expired
Authorization: Bearer <admin-jwt>
```

Or call the SQL function from Supabase.

## 5. First admin

Register once with the email set in `ADMIN_EMAIL`. That account is admin + primary owner.
