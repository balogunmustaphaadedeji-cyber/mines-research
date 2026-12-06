from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import get_settings

settings = get_settings()

# Ensure data directory exists for local SQLite fallback
Path(settings.DATA_DIR).mkdir(parents=True, exist_ok=True)

db_url = settings.DATABASE_URL

# Normalize SQLite path under DATA_DIR
if db_url.startswith("sqlite") and "://" in db_url:
    if "///./" in db_url or db_url.endswith("mines_research.db"):
        db_path = Path(settings.DATA_DIR) / "mines_research.db"
        db_url = f"sqlite+aiosqlite:///{db_path}"

# Convert postgres:// to postgresql+asyncpg://
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif db_url.startswith("postgresql://") and "+asyncpg" not in db_url:
    db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

engine = create_async_engine(
    db_url,
    echo=settings.DEBUG,
    future=True,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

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
    """Create tables if they do not exist (dev / first boot).
    Production should apply supabase/migrations/*.sql instead.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
