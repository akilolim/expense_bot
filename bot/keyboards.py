"""
Клавиатуры бота: reply- и inline-разметки.
"""

from __future__ import annotations

from typing import Sequence

from telebot.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from database.models import Category, Expense


# ─── Reply-клавиатуры ─────────────────────────────────────────────────────────

def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню (постоянная клавиатура снизу)."""
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        KeyboardButton("➕ Добавить расход"),
        KeyboardButton("📊 Мои расходы"),
        KeyboardButton("📈 Графики"),
        KeyboardButton("💰 Бюджет"),
        KeyboardButton("📤 Экспорт"),
        KeyboardButton("ℹ️ Помощь"),
    )
    return kb


# ─── Inline-клавиатуры ────────────────────────────────────────────────────────

def categories_keyboard(categories: Sequence[Category]) -> InlineKeyboardMarkup:
    """Список категорий для выбора при добавлении расхода."""
    kb = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton(
            text=f"{cat.emoji} {cat.name}",
            callback_data=f"cat_{cat.id}",
        )
        for cat in categories
    ]
    kb.add(*buttons)
    kb.row(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
    return kb


def period_keyboard() -> InlineKeyboardMarkup:
    """📅 Выбор периода для просмотра расходов."""
    kb = InlineKeyboardMarkup(row_width=3)
    kb.add(
        InlineKeyboardButton("Сегодня", callback_data="period_today"),
        InlineKeyboardButton("Неделя",  callback_data="period_week"),
        InlineKeyboardButton("Месяц",   callback_data="period_month"),
    )
    kb.row(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
    return kb


def charts_keyboard() -> InlineKeyboardMarkup:
    """Выбор типа графика."""
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🗄 По категориям", callback_data="chart_categories"),
        InlineKeyboardButton("📊 По дням",       callback_data="chart_days"),
    )
    kb.row(InlineKeyboardButton("❌ Отмена", callback_data="cancel"))
    return kb


def skip_comment_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура при вводе комментария — можно пропустить."""
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("⏭ Пропустить", callback_data="skip_comment"),
        InlineKeyboardButton("❌ Отмена",     callback_data="cancel"),
    )
    return kb


def expenses_list_keyboard(expenses: Sequence[Expense]) -> InlineKeyboardMarkup:
    """Список расходов с кнопками удаления (максимум 15 записей)."""
    kb = InlineKeyboardMarkup(row_width=1)
    for exp in expenses[:15]:
        label = (
            f"🗑 #{exp.id} {exp.expense_date.strftime('%d.%m')} "
            f"— {exp.amount:,.0f} ₽ [{exp.category.name}]"
        )
        kb.add(InlineKeyboardButton(label, callback_data=f"del_{exp.id}"))
    kb.row(InlineKeyboardButton("❌ Закрыть", callback_data="cancel"))
    return kb


def confirm_delete_keyboard(expense_id: int) -> InlineKeyboardMarkup:
    """Подтверждение удаления расхода."""
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("✅ Удалить",  callback_data=f"confirm_del_{expense_id}"),
        InlineKeyboardButton("❌ Отмена",   callback_data="cancel"),
    )
    return kb


def set_budget_keyboard() -> InlineKeyboardMarkup:
    """Кнопка перехода к установке бюджета."""
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("✏️ Установить бюджет", callback_data="set_budget"))
    kb.row(InlineKeyboardButton("❌ Закрыть", callback_data="cancel"))
    return kb
