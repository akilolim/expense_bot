"""
Общие фикстуры pytest для тестирования бота.
Использует in-memory SQLite для изоляции тестов.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Добавляем корень проекта в sys.path, чтобы импорты работали без установки пакета
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.models import Base, Category, User

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def async_engine():
    """Асинхронный движок с in-memory базой данных."""
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def async_session(async_engine):
    """Открытая сессия к тестовой БД."""
    session_maker = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        yield session


@pytest_asyncio.fixture
async def sample_user(async_session: AsyncSession) -> User:
    """Готовый пользователь и его категории в тестовой БД."""
    from database.queries import get_or_create_user

    async with async_session.begin():
        user = await get_or_create_user(
            session=async_session,
            telegram_id=123456789,
            first_name="Тест",
            username="test_user",
        )
    return user


@pytest_asyncio.fixture
async def sample_category(async_session: AsyncSession, sample_user: User) -> Category:
    """Первая категория тестового пользователя."""
    from sqlalchemy import select

    result = await async_session.execute(
        select(Category).where(Category.user_id == sample_user.id).limit(1)
    )
    return result.scalar_one()
