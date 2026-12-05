# Mines Research (unified)

**One folder. One deploy.** Frontend and backend live together.

```
mines-research/          ← upload THIS to GitHub
├── app/                 # FastAPI (API + serves the SPA)
├── frontend/            # React source (built into static/)
├── static/              # created by build (SPA files)
├── requirements.txt
├── render.yaml          # single Render Web Service
├── build.sh
└── README.md
```

No separate frontend or backend services. FastAPI serves `/api/*` and the React UI from the same process.

## Status

- Hash engine (SHA-512, decimal, verification): implemented
- Board candidates: **UNVERIFIED** research only
- Spribe does not publish the mine-position mapping

## Local run

```bash
pip install -r requirements.txt
mkdir -p data

# Full UI
./build.sh
uvicorn app.main:app --host 0.0.0.0 --port 8000
# open http://localhost:8000
```

**Dev (React hot reload):**

```bash
# Terminal 1
uvicorn app.main:app --reload --port 8000

# Terminal 2
cd frontend && npm install && npm run dev
# http://localhost:5173
```

## Tests

```bash
PYTHONPATH=. pytest app/tests/ -v
```

## Deploy to Render (ONE Web Service)

1. Put this entire folder on GitHub (repo root = this folder).
2. Render → New → Blueprint → select the repo (uses `render.yaml`).
3. No persistent disk is configured in the free plan. Research history may be lost after a restart or redeploy.
4. Deploy. Open the service URL — UI and API are both there.

On the free plan, SQLite history is stored on temporary local storage and may be lost after a restart or redeploy. Use paid persistent storage or an external database for durable history.

## Manual Web Service settings

| Field | Value |
|-------|--------|
| Build | `pip install -r requirements.txt && cd frontend && npm install && npm run build && cd .. && rm -rf static && mkdir -p static && cp -r frontend/dist/* static/` |
| Start | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Disk | None on the free plan |
| Env | `DATA_DIR=./data` `DATABASE_URL=sqlite+aiosqlite:///./data/mines_research.db` |
