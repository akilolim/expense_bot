"""
Тесты SQL-запросов из database/queries.py.
Все операции выполняются на in-memory SQLite.
SQLAlchemy 2.0 использует autobegin: явный begin() в методах не нужен.
"""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Category, User
from database.queries import (
    add_expense,
    delete_expense,
    get_current_budget,
    get_expenses_by_category_for_month,
    get_expenses_by_day_for_month,
    get_expenses_month,
    get_expenses_today,
    get_expenses_week,
    get_or_create_user,
    get_total_spent_month,
    get_user_categories,
    record_budget_alert_if_new,
    upsert_budget,
)


# ─── Тесты get_or_create_user ─────────────────────────────────────────────────

class TestGetOrCreateUser:

    async def test_creates_new_user(self, async_session: AsyncSession) -> None:
        """Первый вызов создаёт пользователя и возвращает объект с id."""
        user = await get_or_create_user(async_session, 999, "Новый")
        await async_session.flush()

        assert user.id is not None
        assert user.first_name == "Новый"

    async def test_returns_existing_user(self, async_session: AsyncSession) -> None:
        """Повторный вызов возвращает того же пользователя без дубликата."""
        u1 = await get_or_create_user(async_session, 777, "Алиса")
        await async_session.flush()
        await async_session.commit()

        u2 = await get_or_create_user(async_session, 777, "Алиса2")
        await async_session.flush()

        assert u1.id == u2.id
        assert u2.first_name == "Алиса"  # имя не меняется при повторном get

    async def test_seeds_default_categories(
        self, async_session: AsyncSession
    ) -> None:
        """Для нового пользователя создаются стандартные категории."""
        user = await get_or_create_user(async_session, 888, "Боб")
        await async_session.flush()
        await async_session.commit()

        categories = await get_user_categories(async_session, user.id)
        assert len(categories) > 0
        assert all(c.is_default for c in categories)


# ─── Тесты добавления и получения расходов ───────────────────────────────────

class TestExpenseQueries:

    async def test_add_expense_returns_with_category(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """add_expense возвращает объект с загруженной категорией."""
        expense = await add_expense(
            session=async_session,
            user_id=sample_user.id,
            category_id=sample_category.id,
            amount=350.0,
            comment="Обед",
        )
        assert expense.id is not None
        assert expense.amount == 350.0
        assert expense.category.id == sample_category.id

    async def test_get_expenses_today(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """get_expenses_today возвращает только сегодняшние расходы."""
        await add_expense(async_session, sample_user.id, sample_category.id, 100.0)
        await add_expense(
            async_session, sample_user.id, sample_category.id, 200.0,
            expense_date=date(2020, 1, 1),  # прошлое — не должно попасть
        )
        await async_session.flush()

        expenses = await get_expenses_today(async_session, sample_user.id)
        assert all(e.expense_date == date.today() for e in expenses)
        assert any(e.amount == 100.0 for e in expenses)

    async def test_get_expenses_month_total(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """Сумма расходов за месяц считается корректно."""
        today = date.today()
        await add_expense(async_session, sample_user.id, sample_category.id, 500.0)
        await add_expense(async_session, sample_user.id, sample_category.id, 300.0)
        await async_session.flush()

        total = await get_total_spent_month(async_session, sample_user.id, today.month, today.year)
        assert total >= 800.0

    async def test_delete_expense(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """delete_expense удаляет запись и возвращает True."""
        expense = await add_expense(
            async_session, sample_user.id, sample_category.id, 750.0
        )
        await async_session.flush()
        expense_id = expense.id

        deleted = await delete_expense(async_session, expense_id, sample_user.id)
        assert deleted is True

        expenses = await get_expenses_today(async_session, sample_user.id)
        assert not any(e.id == expense_id for e in expenses)

    async def test_delete_expense_wrong_user(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """Нельзя удалить расход другого пользователя."""
        expense = await add_expense(
            async_session, sample_user.id, sample_category.id, 100.0
        )
        await async_session.flush()

        deleted = await delete_expense(async_session, expense.id, user_id=9999)
        assert deleted is False

    async def test_expenses_by_category(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """get_expenses_by_category_for_month возвращает агрегацию по категориям."""
        today = date.today()
        await add_expense(async_session, sample_user.id, sample_category.id, 400.0)
        await add_expense(async_session, sample_user.id, sample_category.id, 600.0)
        await async_session.flush()

        result = await get_expenses_by_category_for_month(
            async_session, sample_user.id, today.month, today.year
        )
        assert len(result) >= 1
        totals = [total for _, _, total in result]
        assert any(t >= 1000.0 for t in totals)

    async def test_expenses_by_day(
        self,
        async_session: AsyncSession,
        sample_user: User,
        sample_category: Category,
    ) -> None:
        """get_expenses_by_day_for_month группирует расходы по дням."""
        today = date.today()
        await add_expense(async_session, sample_user.id, sample_category.id, 200.0)
        await async_session.flush()

        result = await get_expenses_by_day_for_month(
            async_session, sample_user.id, today.month, today.year
        )
        assert len(result) >= 1
        assert result[-1][0] == today


# ─── Тесты бюджета ────────────────────────────────────────────────────────────

class TestBudgetQueries:

    async def test_upsert_budget_creates(
        self, async_session: AsyncSession, sample_user: User
    ) -> None:
        """upsert_budget создаёт новый бюджет."""
        today = date.today()
        budget = await upsert_budget(
            async_session, sample_user.id, 20000.0, today.month, today.year
        )
        await async_session.flush()

        assert budget.id is not None
        assert budget.amount == 20000.0

    async def test_upsert_budget_updates(
        self, async_session: AsyncSession, sample_user: User
    ) -> None:
        """upsert_budget обновляет существующий бюджет, а не создаёт дубликат."""
        today = date.today()
        b1 = await upsert_budget(
            async_session, sample_user.id, 10000.0, today.month, today.year
        )
        await async_session.flush()
        await async_session.commit()

        b2 = await upsert_budget(
            async_session, sample_user.id, 25000.0, today.month, today.year
        )
        await async_session.flush()

        assert b1.id == b2.id
        assert b2.amount == 25000.0

    async def test_get_current_budget_none(
        self, async_session: AsyncSession, sample_user: User
    ) -> None:
        """get_current_budget возвращает None, если бюджет не задан."""
        budget = await get_current_budget(async_session, sample_user.id, month=1, year=2000)
        assert budget is None

    async def test_budget_alert_deduplication(
        self, async_session: AsyncSession, sample_user: User
    ) -> None:
        """record_budget_alert_if_new не дублирует уведомления за один месяц."""
        today = date.today()
        budget = await upsert_budget(
            async_session, sample_user.id, 5000.0, today.month, today.year
        )
        await async_session.flush()

        first = await record_budget_alert_if_new(
            async_session, sample_user.id, budget.id, 80
        )
        second = await record_budget_alert_if_new(
            async_session, sample_user.id, budget.id, 80
        )
        await async_session.flush()

        assert first is True   # первое уведомление — создать
        assert second is False  # повторное — пропустить
