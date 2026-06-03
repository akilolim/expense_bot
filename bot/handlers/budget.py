"""
Управление месячным бюджетом:
- просмотр текущего бюджета и прогресс-бара
- установка нового лимита (FSM)
"""

from __future__ import annotations

from datetime import date

from telebot.async_telebot import AsyncTeleBot
from telebot.types import CallbackQuery, Message

from bot.keyboards import main_menu_keyboard, set_budget_keyboard
from bot.states import BudgetStates
from database.engine import async_session_maker
from database.queries import (
    get_current_budget,
    get_or_create_user,
    get_total_spent_month,
    upsert_budget,
)

_MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


def register_budget_handlers(bot: AsyncTeleBot) -> None:
    """Регистрирует хендлеры управления бюджетом."""

    # ── Кнопка «💰 Бюджет» ───────────────────────────────────────────────────
    @bot.message_handler(func=lambda m: m.text == "💰 Бюджет")
    async def btn_budget(message: Message) -> None:
        today = date.today()
        async with async_session_maker() as session:
            async with session.begin():
                user = await get_or_create_user(
                    session, message.from_user.id, message.from_user.first_name
                )
                budget = await get_current_budget(session, user.id)
                total_spent = await get_total_spent_month(session, user.id)

        text = _format_budget_status(budget, total_spent, today.month, today.year)
        await bot.send_message(
            message.chat.id,
            text,
            parse_mode="HTML",
            reply_markup=set_budget_keyboard(),
        )

    # ── Кнопка «Установить бюджет» ───────────────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data == "set_budget")
    async def callback_set_budget(call: CallbackQuery) -> None:
        today = date.today()
        month_name = _MONTH_NAMES[today.month - 1]

        await bot.set_state(call.from_user.id, BudgetStates.waiting_amount, call.message.chat.id)
        await bot.answer_callback_query(call.id)
        try:
            await bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None,
            )
        except Exception:
            pass

        await bot.send_message(
            call.message.chat.id,
            f"💰 Введи лимит бюджета на <b>{month_name}</b> в рублях:\n"
            "<i>Например: 30000</i>",
            parse_mode="HTML",
        )

    # ── Ввод суммы бюджета ────────────────────────────────────────────────────
    @bot.message_handler(state=BudgetStates.waiting_amount)
    async def handle_budget_amount(message: Message) -> None:
        raw = message.text.replace(",", ".").replace(" ", "").strip()
        try:
            amount = float(raw)
            if amount <= 0:
                raise ValueError
        except ValueError:
            await bot.send_message(
                message.chat.id,
                "⚠️ Введи корректную сумму (положительное число), например <b>25000</b>:",
                parse_mode="HTML",
            )
            return

        today = date.today()
        async with async_session_maker() as session:
            async with session.begin():
                user = await get_or_create_user(
                    session, message.from_user.id, message.from_user.first_name
                )
                budget = await upsert_budget(session, user.id, amount)
                total_spent = await get_total_spent_month(session, user.id)

        await bot.delete_state(message.from_user.id, message.chat.id)
        month_name = _MONTH_NAMES[today.month - 1]
        text = (
            f"✅ Бюджет на <b>{month_name}</b> установлен: <b>{amount:,.0f} ₽</b>\n\n"
            + _format_budget_status(budget, total_spent, today.month, today.year)
        )
        await bot.send_message(
            message.chat.id,
            text,
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(),
        )


def _format_budget_status(budget, total_spent: float, month: int, year: int) -> str:
    """Форматирует текст с информацией о бюджете и прогресс-баром."""
    month_name = _MONTH_NAMES[month - 1]
    header = f"💰 <b>Бюджет на {month_name} {year}</b>\n\n"

    if budget is None:
        return header + "Бюджет не установлен.\nНажми кнопку ниже, чтобы задать лимит."

    limit = budget.amount
    remaining = limit - total_spent
    percent = min((total_spent / limit) * 100, 100) if limit > 0 else 0

    bar = _progress_bar(percent)
    status_emoji = "🟢" if percent < 80 else ("🟡" if percent < 100 else "🔴")

    return (
        f"{header}"
        f"{status_emoji} Лимит:     <b>{limit:>12,.0f} ₽</b>\n"
        f"Потрачено: <b>{total_spent:>12,.0f} ₽</b>\n"
        f"Осталось:  <b>{remaining:>12,.0f} ₽</b>\n\n"
        f"{bar} {percent:.1f}%"
    )


def _progress_bar(percent: float, width: int = 15) -> str:
    """Рисует текстовый прогресс-бар."""
    filled = round(percent / 100 * width)
    filled = max(0, min(filled, width))
    return f"[{'█' * filled}{'░' * (width - filled)}]"
