"""
Генерация и отправка графиков расходов.
"""

from __future__ import annotations

from datetime import date

from telebot.async_telebot import AsyncTeleBot
from telebot.types import CallbackQuery, Message

from bot.keyboards import charts_keyboard, main_menu_keyboard
from database.engine import async_session_maker
from database.queries import (
    get_expenses_by_category_for_month,
    get_expenses_by_day_for_month,
    get_or_create_user,
)
from services.chart_service import (
    generate_category_pie_chart,
    generate_daily_bar_chart,
)

_MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


def register_chart_handlers(bot: AsyncTeleBot) -> None:
    """Регистрирует хендлеры генерации графиков."""

    # ── Кнопка «📈 Графики» ───────────────────────────────────────────────────
    @bot.message_handler(func=lambda m: m.text == "📈 Графики")
    async def btn_charts(message: Message) -> None:
        today = date.today()
        month_name = _MONTH_NAMES[today.month - 1]
        await bot.send_message(
            message.chat.id,
            f"📈 <b>Выбери тип графика</b> (данные за {month_name}):",
            parse_mode="HTML",
            reply_markup=charts_keyboard(),
        )

    # ── График по категориям (круговая диаграмма) ─────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data == "chart_categories")
    async def callback_chart_categories(call: CallbackQuery) -> None:
        await bot.answer_callback_query(call.id, "⏳ Генерирую график…")
        try:
            await bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None,
            )
        except Exception:
            pass

        today = date.today()
        async with async_session_maker() as session:
            async with session.begin():
                user = await get_or_create_user(
                    session, call.from_user.id, call.from_user.first_name
                )
                data = await get_expenses_by_category_for_month(session, user.id)

        image_bytes = generate_category_pie_chart(data, today.month, today.year)

        await bot.send_photo(
            call.message.chat.id,
            photo=image_bytes,
            caption=f"🗄 Расходы по категориям — {_MONTH_NAMES[today.month - 1]} {today.year}",
            reply_markup=main_menu_keyboard(),
        )

    # ── График по дням (столбчатая диаграмма) ────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data == "chart_days")
    async def callback_chart_days(call: CallbackQuery) -> None:
        await bot.answer_callback_query(call.id, "⏳ Генерирую график…")
        try:
            await bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None,
            )
        except Exception:
            pass

        today = date.today()
        async with async_session_maker() as session:
            async with session.begin():
                user = await get_or_create_user(
                    session, call.from_user.id, call.from_user.first_name
                )
                data = await get_expenses_by_day_for_month(session, user.id)

        image_bytes = generate_daily_bar_chart(data, today.month, today.year)

        await bot.send_photo(
            call.message.chat.id,
            photo=image_bytes,
            caption=f"📊 Расходы по дням — {_MONTH_NAMES[today.month - 1]} {today.year}",
            reply_markup=main_menu_keyboard(),
        )
