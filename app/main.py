from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.core.config import get_settings
from app.core.database import init_db, AsyncSessionLocal
from app.api.routes import router
from app.api.prediction_routes import router as prediction_router
from app.services import settings_service as ss

# Register all models so metadata is complete
from app.models import (  # noqa: F401
    User, Payment, Prediction, RoundReview, Round,
    AppSetting, PaymentMethod, AlgorithmVersion, AdminAuditLog,
)

settings = get_settings()
ROOT = Path(__file__).resolve().parent.parent
STATIC_CANDIDATES = [ROOT / "static", ROOT / "frontend" / "dist"]


def find_static_dir():
    for p in STATIC_CANDIDATES:
        if p.is_dir() and (p / "index.html").exists():
            return p
    return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    async with AsyncSessionLocal() as db:
        try:
            await ss.ensure_default_payment_methods(db)
            await ss.ensure_default_algorithm(db)
            await db.commit()
        except Exception:
            await db.rollback()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Mines Research – Pay-per-round experimental predictions. Anonymous guest sessions. Not a verified winning system.",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
app.include_router(prediction_router, prefix="/api")


@app.get("/api")
async def api_root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/api/health",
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
        return {"message": "API running. Build frontend with ./build.sh", "docs": "/docs"}
