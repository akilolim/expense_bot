"""
Все SQL-запросы к базе данных (минимум 10).
Используется SQLAlchemy Core + ORM expressions.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional, Sequence

from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from config import BUDGET_ALERT_THRESHOLDS, DEFAULT_CATEGORIES
from database.models import Budget, BudgetAlert, Category, Expense, User


# ─── Вспомогательная функция ─────────────────────────────────────────────────

def _month_date_range(month: int, year: int) -> tuple[date, date]:
    """Возвращает первый и последний день заданного месяца."""
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(year, month + 1, 1) - timedelta(days=1)
    return start, end


# ═══════════════════════════════════════════════════════════════════════════════
# Запросы к таблице users
# ═══════════════════════════════════════════════════════════════════════════════

# ── Запрос 1 ──────────────────────────────────────────────────────────────────
async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    first_name: str,
    username: Optional[str] = None,
    last_name: Optional[str] = None,
) -> User:
    """
    Возвращает существующего пользователя или создаёт нового.
    При создании автоматически генерирует набор стандартных категорий.
    """
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            telegram_id=telegram_id,
            first_name=first_name,
            username=username,
            last_name=last_name,
        )
        session.add(user)
        await session.flush()  # получаем user.id без commit
        await _seed_default_categories(session, user.id)
    return user


async def _seed_default_categories(session: AsyncSession, user_id: int) -> None:
    """Заполняет таблицу categories стандартными категориями для нового пользователя."""
    for item in DEFAULT_CATEGORIES:
        session.add(
            Category(
                name=item["name"],
                emoji=item["emoji"],
                user_id=user_id,
                is_default=True,
            )
        )
    await session.flush()


# ═══════════════════════════════════════════════════════════════════════════════
# Запросы к таблице categories
# ═══════════════════════════════════════════════════════════════════════════════

# ── Запрос 2 ──────────────────────────────────────────────────────────────────
async def get_user_categories(
    session: AsyncSession,
    user_id: int,
) -> Sequence[Category]:
    """Возвращает все категории пользователя, отсортированные по названию."""
    result = await session.execute(
        select(Category)
        .where(Category.user_id == user_id)
        .order_by(Category.name)
    )
    return result.scalars().all()


# ── Запрос 3 ──────────────────────────────────────────────────────────────────
async def get_category_by_id(
    session: AsyncSession,
    category_id: int,
    user_id: int,
) -> Optional[Category]:
    """Возвращает категорию по id, проверяя принадлежность пользователю."""
    result = await session.execute(
        select(Category).where(
            and_(Category.id == category_id, Category.user_id == user_id)
        )
    )
    return result.scalar_one_or_none()


# ═══════════════════════════════════════════════════════════════════════════════
# Запросы к таблице expenses
# ═══════════════════════════════════════════════════════════════════════════════

# ── Запрос 4 ──────────────────────────────────────────────────────────────────
async def add_expense(
    session: AsyncSession,
    user_id: int,
    category_id: int,
    amount: float,
    comment: Optional[str] = None,
    expense_date: Optional[date] = None,
) -> Expense:
    """Добавляет новый расход и сразу загружает связанную категорию."""
    expense = Expense(
        user_id=user_id,
        category_id=category_id,
        amount=amount,
        comment=comment,
        expense_date=expense_date or date.today(),
    )
    session.add(expense)
    await session.flush()
    # Принудительно загружаем категорию, пока сессия открыта
    await session.refresh(expense, attribute_names=["category"])
    return expense


# ── Запрос 5 ──────────────────────────────────────────────────────────────────
async def get_expenses_for_period(
    session: AsyncSession,
    user_id: int,
    start_date: date,
    end_date: date,
) -> Sequence[Expense]:
    """Возвращает расходы за указанный период (с загруженной категорией)."""
    result = await session.execute(
        select(Expense)
        .options(selectinload(Expense.category))
        .where(
            and_(
                Expense.user_id == user_id,
                Expense.expense_date >= start_date,
                Expense.expense_date <= end_date,
            )
        )
        .order_by(Expense.expense_date.desc(), Expense.created_at.desc())
    )
    return result.scalars().all()


# ── Запрос 6 ──────────────────────────────────────────────────────────────────
async def get_expenses_today(
    session: AsyncSession,
    user_id: int,
) -> Sequence[Expense]:
    """Расходы за сегодня."""
    today = date.today()
    return await get_expenses_for_period(session, user_id, today, today)


# ── Запрос 7 ──────────────────────────────────────────────────────────────────
async def get_expenses_week(
    session: AsyncSession,
    user_id: int,
) -> Sequence[Expense]:
    """Расходы за текущую неделю (пн–сег.)."""
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    return await get_expenses_for_period(session, user_id, week_start, today)


# ── Запрос 8 ──────────────────────────────────────────────────────────────────
async def get_expenses_month(
    session: AsyncSession,
    user_id: int,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> Sequence[Expense]:
    """Расходы за заданный месяц (по умолчанию — текущий)."""
    today = date.today()
    start, end = _month_date_range(month or today.month, year or today.year)
    return await get_expenses_for_period(session, user_id, start, end)


# ── Запрос 9 ──────────────────────────────────────────────────────────────────
async def delete_expense(
    session: AsyncSession,
    expense_id: int,
    user_id: int,
) -> bool:
    """
    Удаляет расход по id.
    Проверяет принадлежность пользователю через WHERE user_id=…
    Возвращает True, если запись была удалена.
    """
    result = await session.execute(
        delete(Expense).where(
            and_(Expense.id == expense_id, Expense.user_id == user_id)
        )
    )
    return result.rowcount > 0


# ── Запрос 10 ─────────────────────────────────────────────────────────────────
async def get_expenses_by_category_for_month(
    session: AsyncSession,
    user_id: int,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> list[tuple[str, str, float]]:
    """
    Агрегация расходов по категориям за месяц (для круговой диаграммы).
    Возвращает список (name, emoji, total_amount).
    """
    today = date.today()
    start, end = _month_date_range(month or today.month, year or today.year)

    result = await session.execute(
        select(
            Category.name,
            Category.emoji,
            func.sum(Expense.amount).label("total"),
        )
        .join(Expense, Expense.category_id == Category.id)
        .where(
            and_(
                Expense.user_id == user_id,
                Expense.expense_date >= start,
                Expense.expense_date <= end,
            )
        )
        .group_by(Category.id, Category.name, Category.emoji)
        .order_by(func.sum(Expense.amount).desc())
    )
    return [(row.name, row.emoji, float(row.total)) for row in result.all()]


# ── Запрос 11 ─────────────────────────────────────────────────────────────────
async def get_expenses_by_day_for_month(
    session: AsyncSession,
    user_id: int,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> list[tuple[date, float]]:
    """
    Агрегация расходов по дням за месяц (для столбчатой диаграммы).
    Возвращает список (expense_date, total_amount), отсортированный по дате.
    """
    today = date.today()
    start, end = _month_date_range(month or today.month, year or today.year)

    result = await session.execute(
        select(
            Expense.expense_date,
            func.sum(Expense.amount).label("total"),
        )
        .where(
            and_(
                Expense.user_id == user_id,
                Expense.expense_date >= start,
                Expense.expense_date <= end,
            )
        )
        .group_by(Expense.expense_date)
        .order_by(Expense.expense_date)
    )
    return [(row.expense_date, float(row.total)) for row in result.all()]


# ─── Запросы к таблицам budgets / budget_alerts ───────────────────────────────

# ── Запрос 12 ─────────────────────────────────────────────────────────────────
async def get_current_budget(
    session: AsyncSession,
    user_id: int,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> Optional[Budget]:
    """Возвращает бюджет пользователя за заданный месяц или None."""
    today = date.today()
    result = await session.execute(
        select(Budget).where(
            and_(
                Budget.user_id == user_id,
                Budget.month == (month or today.month),
                Budget.year == (year or today.year),
            )
        )
    )
    return result.scalar_one_or_none()


# ── Запрос 13 ─────────────────────────────────────────────────────────────────
async def upsert_budget(
    session: AsyncSession,
    user_id: int,
    amount: float,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> Budget:
    """Создаёт новый бюджет или обновляет существующий (upsert)."""
    today = date.today()
    target_month = month or today.month
    target_year = year or today.year

    existing = await get_current_budget(session, user_id, target_month, target_year)
    if existing:
        existing.amount = amount
        await session.flush()
        return existing

    budget = Budget(
        user_id=user_id,
        amount=amount,
        month=target_month,
        year=target_year,
    )
    session.add(budget)
    await session.flush()
    return budget


# ── Запрос 14 ─────────────────────────────────────────────────────────────────
async def get_total_spent_month(
    session: AsyncSession,
    user_id: int,
    month: Optional[int] = None,
    year: Optional[int] = None,
) -> float:
    """Суммарные расходы пользователя за месяц (SUM)."""
    today = date.today()
    start, end = _month_date_range(month or today.month, year or today.year)

    result = await session.execute(
        select(func.sum(Expense.amount)).where(
            and_(
                Expense.user_id == user_id,
                Expense.expense_date >= start,
                Expense.expense_date <= end,
            )
        )
    )
    value = result.scalar_one_or_none()
    return float(value) if value else 0.0


# ── Запрос 15 ─────────────────────────────────────────────────────────────────
async def record_budget_alert_if_new(
    session: AsyncSession,
    user_id: int,
    budget_id: int,
    threshold_percent: int,
) -> bool:
    """
    Проверяет, было ли уже отправлено уведомление на данный порог в текущем месяце.
    Если нет — создаёт запись и возвращает True (нужно уведомить).
    Если да — возвращает False.
    """
    today = date.today()
    month_start = datetime(today.year, today.month, 1)

    result = await session.execute(
        select(BudgetAlert).where(
            and_(
                BudgetAlert.user_id == user_id,
                BudgetAlert.budget_id == budget_id,
                BudgetAlert.threshold_percent == threshold_percent,
                BudgetAlert.sent_at >= month_start,
            )
        )
    )
    if result.scalar_one_or_none() is not None:
        return False  # уже уведомляли

    session.add(
        BudgetAlert(
            user_id=user_id,
            budget_id=budget_id,
            threshold_percent=threshold_percent,
        )
    )
    await session.flush()
    return True
