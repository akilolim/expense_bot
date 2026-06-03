"""
Асинхронный движок SQLAlchemy и фабрика сессий.
"""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config import DATABASE_URL
from database.models import Base

# Глобальный движок (создаётся один раз при старте)
engine: AsyncEngine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
)

# Фабрика сессий
async_session_maker: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def create_tables() -> None:
    """Создаёт все таблицы, если они ещё не существуют."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables() -> None:
    """Удаляет все таблицы (используется в тестах)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
