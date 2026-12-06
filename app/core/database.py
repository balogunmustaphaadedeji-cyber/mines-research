from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import get_settings

settings = get_settings()

# Ensure data directory exists (Render persistent disk at /data, or local fallback)
data_dir = Path(settings.DATA_DIR)
try:
    data_dir.mkdir(parents=True, exist_ok=True)
except Exception:
    # Fallback for local dev when /data is not writable
    data_dir = Path("./data")
    data_dir.mkdir(parents=True, exist_ok=True)

db_url = settings.DATABASE_URL

# Normalize SQLite URL to absolute path under DATA_DIR
if "sqlite" in db_url:
    db_path = data_dir / "mines_research.db"
    db_url = f"sqlite+aiosqlite:///{db_path.resolve()}"

engine_options = {
    "echo": settings.DEBUG,
    "future": True,
}

if "sqlite" in db_url:
    # SQLite NullPool — no pool_size/max_overflow
    pass
else:
    engine_options.update({
        "pool_pre_ping": True,
        "pool_size": 5,
        "max_overflow": 10,
    })

engine = create_async_engine(db_url, **engine_options)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Create all tables on first startup. Data persists on Render disk at /data."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
