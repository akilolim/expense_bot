"""
Просмотр и удаление расходов.
Пользователь выбирает период → видит список с кнопками удаления.
"""

from __future__ import annotations

from typing import Sequence

from telebot.async_telebot import AsyncTeleBot
from telebot.types import CallbackQuery, Message

from bot.keyboards import (
    confirm_delete_keyboard,
    expenses_list_keyboard,
    main_menu_keyboard,
    period_keyboard,
)
from database.engine import async_session_maker
from database.models import Expense
from database.queries import (
    delete_expense,
    get_expenses_month,
    get_expenses_today,
    get_expenses_week,
    get_or_create_user,
)


def register_report_handlers(bot: AsyncTeleBot) -> None:
    """Регистрирует хендлеры просмотра и удаления расходов."""

    # ── Кнопка «📊 Мои расходы» ──────────────────────────────────────────────
    @bot.message_handler(func=lambda m: m.text == "📊 Мои расходы")
    async def btn_my_expenses(message: Message) -> None:
        await bot.send_message(
            message.chat.id,
            "📊 *За какой период показать расходы?*",
            parse_mode="Markdown",
            reply_markup=period_keyboard(),
        )

    # ── Выбор периода ─────────────────────────────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data.startswith("period_"))
    async def callback_period(call: CallbackQuery) -> None:
        period = call.data.split("_")[1]  # today | week | month

        async with async_session_maker() as session:
            async with session.begin():
                user = await get_or_create_user(
                    session, call.from_user.id, call.from_user.first_name
                )
                if period == "today":
                    expenses = await get_expenses_today(session, user.id)
                    title = "сегодня"
                elif period == "week":
                    expenses = await get_expenses_week(session, user.id)
                    title = "неделю"
                else:
                    expenses = await get_expenses_month(session, user.id)
                    title = "месяц"

        await bot.answer_callback_query(call.id)
        try:
            await bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None,
            )
        except Exception:
            pass

        text = _format_expenses(expenses, title)
        if expenses:
            await bot.send_message(
                call.message.chat.id,
                text,
                parse_mode="HTML",
                reply_markup=expenses_list_keyboard(expenses),
            )
        else:
            await bot.send_message(
                call.message.chat.id,
                text,
                parse_mode="HTML",
                reply_markup=main_menu_keyboard(),
            )

    # ── Нажатие на кнопку удаления → подтверждение ───────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data.startswith("del_"))
    async def callback_delete_expense(call: CallbackQuery) -> None:
        expense_id = int(call.data.split("_")[1])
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
            f"❓ Удалить запись <b>#{expense_id}</b>?",
            parse_mode="HTML",
            reply_markup=confirm_delete_keyboard(expense_id),
        )

    # ── Подтверждение удаления ────────────────────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data.startswith("confirm_del_"))
    async def callback_confirm_delete(call: CallbackQuery) -> None:
        expense_id = int(call.data.split("_")[2])

        async with async_session_maker() as session:
            async with session.begin():
                user = await get_or_create_user(
                    session, call.from_user.id, call.from_user.first_name
                )
                deleted = await delete_expense(session, expense_id, user.id)

        await bot.answer_callback_query(call.id)
        try:
            await bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None,
            )
        except Exception:
            pass

        if deleted:
            await bot.send_message(
                call.message.chat.id,
                f"🗑 Расход <b>#{expense_id}</b> удалён.",
                parse_mode="HTML",
                reply_markup=main_menu_keyboard(),
            )
        else:
            await bot.send_message(
                call.message.chat.id,
                "⚠️ Запись не найдена или уже удалена.",
                reply_markup=main_menu_keyboard(),
            )


def _format_expenses(expenses: Sequence[Expense], period: str) -> str:
    """Форматирует список расходов в читаемый текст (HTML)."""
    if not expenses:
        return f"📭 Расходов за <b>{period}</b> не найдено."

    total = sum(e.amount for e in expenses)
    lines = [f"📊 <b>Расходы за {period}</b>\n"]
    for exp in expenses:
        comment = f"  💬 <i>{exp.comment}</i>" if exp.comment else ""
        lines.append(
            f"• #{exp.id} <b>{exp.expense_date.strftime('%d.%m')}</b> "
            f"{exp.category.name} — <b>{exp.amount:,.0f} ₽</b>"
            + (f"\n{comment}" if comment else "")
        )
    lines.append(f"\n<b>Итого: {total:,.2f} ₽</b>")
    if len(expenses) > 15:
        lines.append(f"\n<i>⚠️ Показаны последние 15 из {len(expenses)} записей</i>")
    return "\n".join(lines)
