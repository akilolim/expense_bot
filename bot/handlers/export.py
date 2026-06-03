"""
Экспорт расходов за текущий месяц в CSV-файл.
"""

from __future__ import annotations

from datetime import date

from telebot.async_telebot import AsyncTeleBot
from telebot.types import Message

from bot.keyboards import main_menu_keyboard
from database.engine import async_session_maker
from database.queries import get_expenses_month, get_or_create_user
from services.export_service import generate_csv_export

_MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


def register_export_handlers(bot: AsyncTeleBot) -> None:
    """Регистрирует хендлер экспорта данных."""

    @bot.message_handler(func=lambda m: m.text == "📤 Экспорт")
    async def btn_export(message: Message) -> None:
        today = date.today()
        month_name = _MONTH_NAMES[today.month - 1]

        await bot.send_message(
            message.chat.id,
            f"⏳ Подготавливаю CSV за <b>{month_name} {today.year}</b>…",
            parse_mode="HTML",
        )

        async with async_session_maker() as session:
            async with session.begin():
                user = await get_or_create_user(
                    session, message.from_user.id, message.from_user.first_name
                )
                expenses = await get_expenses_month(session, user.id)

        if not expenses:
            await bot.send_message(
                message.chat.id,
                f"📭 Нет данных за <b>{month_name}</b> для экспорта.",
                parse_mode="HTML",
                reply_markup=main_menu_keyboard(),
            )
            return

        csv_bytes = generate_csv_export(list(expenses), today.month, today.year)
        filename = f"expenses_{today.year}_{today.month:02d}.csv"

        await bot.send_document(
            message.chat.id,
            document=(filename, csv_bytes),
            caption=(
                f"📤 Экспорт расходов за <b>{month_name} {today.year}</b>\n"
                f"Записей: <b>{len(expenses)}</b> | "
                f"Итого: <b>{sum(e.amount for e in expenses):,.2f} ₽</b>"
            ),
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(),
        )
