from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from config.settings import get_settings


class Base(DeclarativeBase):
    pass


def create_engine_and_session() -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    settings = get_settings()
    engine = create_async_engine(settings.db_url, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    return engine, session_factory


engine, session_factory = create_engine_and_session()


async def init_db(engine_obj: AsyncEngine | None = None) -> None:
    import domain.models  # noqa: F401
    target_engine = engine_obj or engine
    async with target_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
