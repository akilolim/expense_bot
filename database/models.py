"""
SQLAlchemy ORM-модели.
Таблицы: users, categories, expenses, budgets, budget_alerts.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Базовый класс для всех моделей."""


# ─── Таблица 1: пользователи ──────────────────────────────────────────────────

class User(Base):
    """Зарегистрированный пользователь Telegram."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    first_name: Mapped[str] = mapped_column(String(64), nullable=False)
    last_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    expenses: Mapped[list[Expense]] = relationship("Expense", back_populates="user", cascade="all, delete-orphan")
    budgets: Mapped[list[Budget]] = relationship("Budget", back_populates="user", cascade="all, delete-orphan")
    categories: Mapped[list[Category]] = relationship("Category", back_populates="user", cascade="all, delete-orphan")
    budget_alerts: Mapped[list[BudgetAlert]] = relationship("BudgetAlert", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User id={self.id} telegram_id={self.telegram_id} name={self.first_name}>"


# ─── Таблица 2: категории расходов ───────────────────────────────────────────

class Category(Base):
    """Категория расхода (стандартная или пользовательская)."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    emoji: Mapped[str] = mapped_column(String(8), nullable=False, default="📦")
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    user: Mapped[Optional[User]] = relationship("User", back_populates="categories")
    expenses: Mapped[list[Expense]] = relationship("Expense", back_populates="category")

    def __repr__(self) -> str:
        return f"<Category id={self.id} name={self.name} emoji={self.emoji}>"

    @property
    def display_name(self) -> str:
        return f"{self.emoji} {self.name}"


# ─── Таблица 3: расходы ──────────────────────────────────────────────────────

class Expense(Base):
    """Запись о конкретном расходе."""

    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped[User] = relationship("User", back_populates="expenses")
    category: Mapped[Category] = relationship("Category", back_populates="expenses")

    def __repr__(self) -> str:
        return f"<Expense id={self.id} amount={self.amount} date={self.expense_date}>"


# ─── Таблица 4: бюджеты ──────────────────────────────────────────────────────

class Budget(Base):
    """Месячный бюджет пользователя."""

    __tablename__ = "budgets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped[User] = relationship("User", back_populates="budgets")
    alerts: Mapped[list[BudgetAlert]] = relationship("BudgetAlert", back_populates="budget", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Budget id={self.id} user_id={self.user_id} amount={self.amount} {self.month}/{self.year}>"


# ─── Таблица 5: уведомления о бюджете ────────────────────────────────────────

class BudgetAlert(Base):
    """Запись об отправленном уведомлении о превышении бюджета."""

    __tablename__ = "budget_alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    budget_id: Mapped[int] = mapped_column(ForeignKey("budgets.id", ondelete="CASCADE"), nullable=False)
    threshold_percent: Mapped[int] = mapped_column(Integer, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped[User] = relationship("User", back_populates="budget_alerts")
    budget: Mapped[Budget] = relationship("Budget", back_populates="alerts")

    def __repr__(self) -> str:
        return f"<BudgetAlert id={self.id} threshold={self.threshold_percent}%>"
