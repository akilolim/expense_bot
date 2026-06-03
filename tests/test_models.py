"""
Тесты ORM-моделей: создание объектов, атрибуты, связи.
"""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from database.models import Budget, BudgetAlert, Category, Expense, User


class TestUserModel:
    """Тесты модели User."""

    async def test_user_creation(self, async_session: AsyncSession) -> None:
        """Пользователь создаётся и сохраняется в БД."""
        user = User(telegram_id=111, first_name="Иван", username="ivan")
        async_session.add(user)
        await async_session.flush()

        assert user.id is not None
        assert user.telegram_id == 111
        assert user.first_name == "Иван"

    async def test_user_optional_fields(self, async_session: AsyncSession) -> None:
        """username и last_name могут быть None."""
        user = User(telegram_id=222, first_name="Мария")
        async_session.add(user)
        await async_session.flush()

        assert user.username is None
        assert user.last_name is None

    async def test_user_repr(self, async_session: AsyncSession) -> None:
        """__repr__ содержит telegram_id."""
        user = User(telegram_id=333, first_name="Пётр")
        async_session.add(user)
        await async_session.flush()

        assert "333" in repr(user)


class TestCategoryModel:
    """Тесты модели Category."""

    async def test_category_display_name(self, sample_category: Category) -> None:
        """display_name объединяет emoji и name."""
        assert sample_category.emoji in sample_category.display_name
        assert sample_category.name in sample_category.display_name

    async def test_category_is_default(self, sample_category: Category) -> None:
        """Созданные через фикстуру категории — стандартные."""
        assert sample_category.is_default is True

    async def test_category_user_relation(
        self, async_session: AsyncSession, sample_user: User, sample_category: Category
    ) -> None:
        """Категория привязана к пользователю."""
        assert sample_category.user_id == sample_user.id


class TestExpenseModel:
    """Тесты модели Expense."""

    async def test_expense_creation(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """Расход создаётся и имеет правильные поля."""
        expense = Expense(
            user_id=sample_user.id,
            category_id=sample_category.id,
            amount=500.0,
            comment="Тест",
            expense_date=date.today(),
        )
        async_session.add(expense)
        await async_session.flush()

        assert expense.id is not None
        assert expense.amount == 500.0
        assert expense.comment == "Тест"

    async def test_expense_nullable_comment(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """Комментарий может быть None."""
        expense = Expense(
            user_id=sample_user.id,
            category_id=sample_category.id,
            amount=100.0,
            expense_date=date.today(),
        )
        async_session.add(expense)
        await async_session.flush()

        assert expense.comment is None


class TestBudgetModel:
    """Тесты модели Budget."""

    async def test_budget_creation(
        self,
        async_session: AsyncSession,
        sample_user: User,
    ) -> None:
        """Бюджет создаётся с корректными полями."""
        budget = Budget(user_id=sample_user.id, amount=15000.0, month=1, year=2025)
        async_session.add(budget)
        await async_session.flush()

        assert budget.id is not None
        assert budget.amount == 15000.0
        assert budget.month == 1
        assert budget.year == 2025

    async def test_budget_repr(
        self,
        async_session: AsyncSession,
        sample_user: User,
    ) -> None:
        """__repr__ содержит amount."""
        budget = Budget(user_id=sample_user.id, amount=20000.0, month=5, year=2025)
        async_session.add(budget)
        await async_session.flush()

        assert "20000" in repr(budget)
