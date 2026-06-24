from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings


_is_sqlite = settings.DATABASE_URL.startswith("sqlite")

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    # SQLite doesn't support connection pooling params
    **({} if _is_sqlite else {"pool_pre_ping": True, "pool_size": 10, "max_overflow": 20}),
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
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
    # Import all models so metadata is populated before create_all
    from app.models import email_trace, dismissed_email  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Add new columns to existing SQLite databases without dropping data
        if _is_sqlite:
            from sqlalchemy import text
            for stmt in [
                "ALTER TABLE applications ADD COLUMN current_round INTEGER DEFAULT 1",
                "ALTER TABLE applications ADD COLUMN archived BOOLEAN DEFAULT 0",
            ]:
                try:
                    await conn.execute(text(stmt))
                except Exception:
                    pass  # Column already exists
