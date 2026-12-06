# Deploy Mines Research on Render (SQLite + Persistent Disk)

## Overview
- **Database:** SQLite on Render persistent disk at `/data/mines_research.db`
- **Auth:** Anonymous guest sessions for customers; temporary `ADMIN_CODE` for admin
- **Payments:** Paystack Checkout (₦100 per prediction, configurable)
- **No Supabase**

## 1. Create Web Service
Use the included `render.yaml` Blueprint, or create a Web Service manually:

- **Runtime:** Python 3
- **Build command:**
  ```
  pip install -r requirements.txt
  cd frontend && npm install && npm run build && cd ..
  rm -rf static && mkdir -p static && cp -r frontend/dist/* static/
  ```
- **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health check path:** `/api/health`

## 2. Persistent Disk (required)
- **Name:** `mines-research-data`
- **Mount path:** `/data`
- **Size:** 1 GB (enough for SQLite)

Without the disk, data is lost on every deploy.

## 3. Environment Variables

| Variable | Required | Notes |
|----------|----------|-------|
| `DATABASE_URL` | Yes | `sqlite+aiosqlite:////data/mines_research.db` |
| `DATA_DIR` | Yes | `/data` |
| `JWT_SECRET` | Yes | Long random string (Render can generate) |
| `ADMIN_CODE` | Yes | Private code for admin login (never commit) |
| `PAYSTACK_SECRET_KEY` | For payments | From Paystack dashboard |
| `PAYSTACK_PUBLIC_KEY` | Optional | If needed by frontend |
| `PAYSTACK_WEBHOOK_SECRET` | Recommended | Or use secret key for HMAC |
| `PAYMENTS_ENABLED` | — | `true` when ready |
| `PAYSTACK_MODE` | — | `test` or `live` |
| `FRONTEND_URL` | Recommended | `https://your-service.onrender.com` |
| `PAYSTACK_CALLBACK_URL` | Recommended | Same as FRONTEND_URL + `/` |
| `CORS_ORIGINS` | — | `*` or your domain |

## 4. Paystack Webhook
Set webhook URL in Paystack to:
`https://your-service.onrender.com/api/payments/webhook`

## 5. Admin Access
Open `/admin-login` and enter the `ADMIN_CODE` from environment variables.
Session lasts 2 hours. The code is never stored in the database.

## 6. First Deploy
Tables are created automatically on startup via SQLAlchemy `create_all`.
