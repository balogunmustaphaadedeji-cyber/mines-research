from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import get_settings

settings = get_settings()

# Ensure data directory exists (important for persistent disk)
Path(settings.DATA_DIR).mkdir(parents=True, exist_ok=True)

# Normalise SQLite URL so the file lives under DATA_DIR
db_url = settings.DATABASE_URL
if db_url.startswith("sqlite") and "://" in db_url:
    # Force path under DATA_DIR if relative
    if "///./" in db_url or db_url.endswith("mines_research.db"):
        db_path = Path(settings.DATA_DIR) / "mines_research.db"
        db_url = f"sqlite+aiosqlite:///{db_path}"

engine = create_async_engine(db_url, echo=settings.DEBUG, future=True)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)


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
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
