# Mines Research v3 — Pay Per Round

Professional light-themed experimental prediction platform.

## Features
- **Anonymous guest sessions** — no customer registration
- **One free prediction**, then ₦100 (configurable) per additional prediction via Paystack
- **Admin access** via temporary `ADMIN_CODE` environment variable (2-hour sessions)
- **SQLite** on Render persistent disk (`/data`)
- **Light theme** — clean white/grey UI with green brand colour

## Local development
```bash
# Backend
export DATA_DIR=./data
export DATABASE_URL=sqlite+aiosqlite:///./data/mines_research.db
export JWT_SECRET=dev-secret
export ADMIN_CODE=12345
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend && npm install && npm run dev
```

## Production
See `DEPLOY_RENDER.md` and `render.yaml`.

## Important
Experimental research tool only. Not a verified winning system.
