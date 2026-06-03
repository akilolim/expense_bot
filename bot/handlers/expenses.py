"""
FSM-диалог добавления расхода.

Шаги:
  1. Пользователь нажимает «➕ Добавить расход»
  2. Бот показывает список категорий (inline-клавиатура)
  3. Пользователь выбирает категорию
  4. Бот просит ввести сумму
  5. Пользователь вводит сумму
  6. Бот просит ввести комментарий (можно пропустить)
  7. Расход сохраняется → проверка бюджета → уведомление при необходимости
"""

from __future__ import annotations

from telebot.async_telebot import AsyncTeleBot
from telebot.types import CallbackQuery, Message

from bot.keyboards import (
    categories_keyboard,
    main_menu_keyboard,
    skip_comment_keyboard,
)
from bot.states import ExpenseStates
from config import BUDGET_ALERT_THRESHOLDS
from database.engine import async_session_maker
from database.queries import (
    add_expense,
    get_current_budget,
    get_or_create_user,
    get_total_spent_month,
    get_user_categories,
    record_budget_alert_if_new,
)


def register_expense_handlers(bot: AsyncTeleBot) -> None:
    """Регистрирует хендлеры добавления расходов."""

    # ── Шаг 1: пользователь нажимает кнопку «Добавить расход» ────────────────
    @bot.message_handler(func=lambda m: m.text == "➕ Добавить расход")
    async def btn_add_expense(message: Message) -> None:
        async with async_session_maker() as session:
            async with session.begin():
                user = await get_or_create_user(
                    session=session,
                    telegram_id=message.from_user.id,
                    first_name=message.from_user.first_name,
                    username=message.from_user.username,
                )
                categories = await get_user_categories(session, user.id)

        if not categories:
            await bot.send_message(
                message.chat.id,
                "⚠️ У тебя нет категорий. Напиши /start для переинициализации.",
            )
            return

        await bot.set_state(message.from_user.id, ExpenseStates.waiting_category, message.chat.id)
        # Сохраняем db_user_id (PK в БД, не telegram_id)
        async with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            data["db_user_id"] = user.id

        await bot.send_message(
            message.chat.id,
            "📂 <b>Выбери категорию расхода:</b>",
            parse_mode="HTML",
            reply_markup=categories_keyboard(categories),
        )

    # ── Шаг 2: пользователь выбирает категорию ────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data.startswith("cat_"))
    async def callback_category_selected(call: CallbackQuery) -> None:
        state = await bot.get_state(call.from_user.id, call.message.chat.id)
        if state is None or "waiting_category" not in str(state):
            await bot.answer_callback_query(call.id)
            return

        category_id = int(call.data.split("_")[1])

        async with bot.retrieve_data(call.from_user.id, call.message.chat.id) as data:
            data["category_id"] = category_id

        await bot.set_state(call.from_user.id, ExpenseStates.waiting_amount, call.message.chat.id)

        try:
            await bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None,
            )
        except Exception:
            pass

        await bot.answer_callback_query(call.id)
        await bot.send_message(
            call.message.chat.id,
            "💸 Введи <b>сумму</b> расхода (например: <code>250</code> или <code>1499.90</code>):",
            parse_mode="HTML",
        )

    # ── Шаг 3: пользователь вводит сумму ─────────────────────────────────────
    @bot.message_handler(state=ExpenseStates.waiting_amount)
    async def handle_amount_input(message: Message) -> None:
        raw = message.text.replace(",", ".").strip()
        try:
            amount = float(raw)
            if amount <= 0:
                raise ValueError
        except ValueError:
            await bot.send_message(
                message.chat.id,
                "⚠️ Введи корректную сумму (положительное число), "
                "например <code>350</code> или <code>1200.50</code>:",
                parse_mode="HTML",
            )
            return

        async with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            data["amount"] = amount

        await bot.set_state(message.from_user.id, ExpenseStates.waiting_comment, message.chat.id)
        await bot.send_message(
            message.chat.id,
            f"✅ Сумма <b>{amount:,.2f} ₽</b> записана.\n\nДобавь комментарий или пропусти:",
            parse_mode="HTML",
            reply_markup=skip_comment_keyboard(),
        )

    # ── Шаг 4а: пользователь вводит комментарий ──────────────────────────────
    @bot.message_handler(state=ExpenseStates.waiting_comment)
    async def handle_comment_input(message: Message) -> None:
        async with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            category_id: int = data["category_id"]
            amount: float = data["amount"]
            db_user_id: int = data["db_user_id"]

        await _save_expense(
            bot=bot,
            chat_id=message.chat.id,
            user_tg_id=message.from_user.id,
            db_user_id=db_user_id,
            category_id=category_id,
            amount=amount,
            comment=message.text.strip(),
        )

    # ── Шаг 4б: пользователь пропускает комментарий ──────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data == "skip_comment")
    async def callback_skip_comment(call: CallbackQuery) -> None:
        state = await bot.get_state(call.from_user.id, call.message.chat.id)
        if state is None or "waiting_comment" not in str(state):
            await bot.answer_callback_query(call.id)
            return

        async with bot.retrieve_data(call.from_user.id, call.message.chat.id) as data:
            category_id: int = data["category_id"]
            amount: float = data["amount"]
            db_user_id: int = data["db_user_id"]

        try:
            await bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None,
            )
        except Exception:
            pass

        await bot.answer_callback_query(call.id)
        await _save_expense(
            bot=bot,
            chat_id=call.message.chat.id,
            user_tg_id=call.from_user.id,
            db_user_id=db_user_id,
            category_id=category_id,
            amount=amount,
            comment=None,
        )


async def _save_expense(
    bot: AsyncTeleBot,
    chat_id: int,
    user_tg_id: int,
    db_user_id: int,
    category_id: int,
    amount: float,
    comment: str | None,
) -> None:
    """Сохраняет расход в БД, сбрасывает состояние, проверяет бюджет."""
    async with async_session_maker() as session:
        async with session.begin():
            expense = await add_expense(
                session=session,
                user_id=db_user_id,
                category_id=category_id,
                amount=amount,
                comment=comment,
            )
            category_display = expense.category.name

    await bot.delete_state(user_tg_id, chat_id)

    comment_line = f"\n💬 <i>{_html(comment)}</i>" if comment else ""
    await bot.send_message(
        chat_id,
        f"✅ <b>Расход добавлен!</b>\n\n"
        f"Категория: <b>{_html(category_display)}</b>\n"
        f"Сумма: <b>{amount:,.2f} ₽</b>"
        f"{comment_line}",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )

    # Проверяем бюджет после каждого добавления
    await _check_budget(bot, chat_id, db_user_id)


async def _check_budget(bot: AsyncTeleBot, chat_id: int, db_user_id: int) -> None:
    """Проверяет превышение бюджета и отправляет уведомление, если нужно."""
    async with async_session_maker() as session:
        async with session.begin():
            budget = await get_current_budget(session, db_user_id)
            if budget is None:
                return

            total_spent = await get_total_spent_month(session, db_user_id)
            percent_spent = (total_spent / budget.amount) * 100

            for threshold in sorted(BUDGET_ALERT_THRESHOLDS):
                if percent_spent >= threshold:
                    should_notify = await record_budget_alert_if_new(
                        session, db_user_id, budget.id, threshold
                    )
                    if should_notify:
                        if threshold >= 100:
                            emoji = "🚨"
                            msg = (
                                f"Бюджет <b>превышен!</b> "
                                f"Потрачено {total_spent:,.0f} ₽ из {budget.amount:,.0f} ₽"
                            )
                        else:
                            emoji = "⚠️"
                            msg = (
                                f"Потрачено уже <b>{threshold}%</b> бюджета — "
                                f"{total_spent:,.0f} ₽ из {budget.amount:,.0f} ₽"
                            )
                        await bot.send_message(
                            chat_id,
                            f"{emoji} <b>Уведомление о бюджете</b>\n\n{msg}",
                            parse_mode="HTML",
                        )


def _html(text: str) -> str:
    """Экранирует спецсимволы HTML: <, >, &."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
