"""
Обработчики стартовых команд (/start, /help) и общей отмены.
Используется HTML-разметка (не MarkdownV2) — надёжнее с динамическими данными.
"""

from __future__ import annotations

from telebot.async_telebot import AsyncTeleBot
from telebot.types import CallbackQuery, Message

from bot.keyboards import main_menu_keyboard
from database.engine import async_session_maker
from database.queries import get_or_create_user


def register_start_handlers(bot: AsyncTeleBot) -> None:
    """Регистрирует хендлеры стартовых команд и отмены."""

    # ── /start ────────────────────────────────────────────────────────────────
    @bot.message_handler(commands=["start"])
    async def cmd_start(message: Message) -> None:
        async with async_session_maker() as session:
            async with session.begin():
                await get_or_create_user(
                    session=session,
                    telegram_id=message.from_user.id,
                    first_name=message.from_user.first_name,
                    username=message.from_user.username,
                    last_name=message.from_user.last_name,
                )

        name = _html(message.from_user.first_name)
        text = (
            f"Привет, <b>{name}</b>!\n\n"
            "Это бот для ведения учёта личных расходов. Функции:\n\n"
            "➕ <b>Добавить расход</b> — зафиксировать трату по категории\n"
            "📊 <b>Мои расходы</b> — история за день / неделю / месяц\n"
            "📈 <b>Графики</b> — наглядная визуализация\n"
            "💰 <b>Бюджет</b> — месячный лимит и уведомления\n"
            "📤 <b>Экспорт</b> — выгрузить данные в CSV\n\n"
            "Выбери действие ниже."
        )
        await bot.send_message(
            message.chat.id,
            text,
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(),
        )

    # ── /help ─────────────────────────────────────────────────────────────────
    @bot.message_handler(commands=["help"])
    async def cmd_help(message: Message) -> None:
        await _send_help(bot, message.chat.id)

    @bot.message_handler(func=lambda m: m.text == "ℹ️ Помощь")
    async def btn_help(message: Message) -> None:
        await _send_help(bot, message.chat.id)

    # ── Универсальная отмена (inline-кнопка «❌ Отмена») ─────────────────────
    @bot.callback_query_handler(func=lambda c: c.data == "cancel")
    async def callback_cancel(call: CallbackQuery) -> None:
        await bot.delete_state(call.from_user.id, call.message.chat.id)
        try:
            await bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None,
            )
        except Exception:
            pass
        await bot.answer_callback_query(call.id, "Операция отменена")
        await bot.send_message(
            call.message.chat.id,
            "❌ Операция отменена. Выбери действие:",
            reply_markup=main_menu_keyboard(),
        )


async def _send_help(bot: AsyncTeleBot, chat_id: int) -> None:
    text = (
        "📖 <b>Справка</b>\n\n"
        "<b>Команды:</b>\n"
        "/start — главное меню\n"
        "/help — эта справка\n\n"
        "<b>Как добавить расход:</b>\n"
        "Нажми «➕ Добавить расход» → выбери категорию → "
        "введи сумму → добавь комментарий (необязательно).\n\n"
        "<b>Как удалить расход:</b>\n"
        "«📊 Мои расходы» → выбери период → нажми кнопку с записью.\n\n"
        "<b>Бюджет:</b>\n"
        "Установи лимит — бот предупредит при 80% и 100%.\n\n"
        "<b>Экспорт:</b>\n"
        "«📤 Экспорт» — CSV-файл за текущий месяц (UTF-8, открывается в Excel)."
    )
    await bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=main_menu_keyboard())


def _html(text: str) -> str:
    """Экранирует спецсимволы HTML."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
