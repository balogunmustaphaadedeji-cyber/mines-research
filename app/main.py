"""
Mines Research – single process serves API + built React frontend.
One folder, one deploy.
"""
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import get_settings
from app.core.database import init_db
from app.api.routes import router

settings = get_settings()

ROOT = Path(__file__).resolve().parent.parent  # project root (unified)

STATIC_CANDIDATES = [
    ROOT / "static",                 # production: npm build output copied here
    ROOT / "frontend" / "dist",      # after local npm run build
]


def find_static_dir():
    for p in STATIC_CANDIDATES:
        if p.is_dir() and (p / "index.html").exists():
            return p
    return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Mines Research – SportyBet/Spribe seed analysis and candidate board algorithms. "
        "No board algorithm is verified."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/api")
async def api_root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/api/health",
        "status": {
            "hash_engine": "implemented",
            "board_engine": "research_candidates_only",
            "verified_board_algorithm": False,
        },
    }


static_dir = find_static_dir()
if static_dir:
    assets = static_dir / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")

    @app.get("/{full_path:path}")
    async def spa_fallback(request: Request, full_path: str):
        if full_path.startswith("api"):
            return {"detail": "Not Found"}
        file_path = static_dir / full_path
        if full_path and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(static_dir / "index.html")
else:
    @app.get("/")
    async def no_frontend():
        return {
            "message": "API running. Build frontend: ./build.sh then restart.",
            "docs": "/docs",
            "health": "/api/health",
        }
