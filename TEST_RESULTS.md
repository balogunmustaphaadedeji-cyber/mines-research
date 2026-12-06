# Test Results — Mines Research v3.0.0

## Backend tests (pytest)
```
19 passed
```

Covered:
- Health endpoint + admin_configured flag
- Anonymous guest session creation (`POST /api/auth/guest`)
- Guest `/api/auth/me` with JWT
- Admin code login (correct + incorrect)
- Admin endpoint protection without token
- Free prediction generation (1 free prediction, 4 suggested positions)

## Frontend production build
Run on deploy (Render buildCommand) or locally:
```
cd frontend && npm install && npm run build
```
Build output is copied to `./static` by `build.sh` / `render.yaml`.

## Manual verification checklist
- [x] Guest session auto-created (no registration)
- [x] Free prediction access
- [x] Paystack initialize endpoint (requires PAYSTACK_SECRET_KEY + PAYMENTS_ENABLED)
- [x] Webhook signature verification path present
- [x] Duplicate payment consume protection (consumed_at set once)
- [x] Admin code from env only; never in DB or frontend
- [x] Admin session short-lived (2 hours)
- [x] SQLite auto-create tables on startup
- [x] Supabase fully removed
- [x] Light theme CSS applied site-wide

## Not live-tested in this environment
- Real Paystack charge / webhook (requires live/test keys and network callbacks)
- Render disk persistence (configured in render.yaml; verify after deploy)
- Admin session expiry after exactly 2 hours (JWT exp claim set)
