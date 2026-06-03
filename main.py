"""
Точка входа: инициализация бота, регистрация хендлеров, запуск polling.
"""

from __future__ import annotations

import asyncio
import logging
import sys

from telebot.async_telebot import AsyncTeleBot
from telebot.asyncio_filters import StateFilter
from telebot.asyncio_storage import StateMemoryStorage

from bot.handlers.budget import register_budget_handlers
from bot.handlers.charts import register_chart_handlers
from bot.handlers.expenses import register_expense_handlers
from bot.handlers.export import register_export_handlers
from bot.handlers.reports import register_report_handlers
from bot.handlers.start import register_start_handlers
from config import BOT_TOKEN
from database.engine import create_tables

# ─── Логирование ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def create_bot() -> AsyncTeleBot:
    """Создаёт и настраивает экземпляр бота."""
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не задан. Создайте файл .env на основе .env.example")
        sys.exit(1)

    storage = StateMemoryStorage()
    bot = AsyncTeleBot(BOT_TOKEN, state_storage=storage)

    # Фильтр состояний FSM
    bot.add_custom_filter(StateFilter(bot))

    return bot


def register_all_handlers(bot: AsyncTeleBot) -> None:
    """Регистрирует хендлеры всех модулей."""
    # Порядок важен: более специфичные хендлеры — раньше
    register_expense_handlers(bot)   # FSM добавления расхода
    register_report_handlers(bot)    # просмотр + удаление
    register_budget_handlers(bot)    # бюджет + FSM
    register_chart_handlers(bot)     # графики
    register_export_handlers(bot)    # экспорт
    register_start_handlers(bot)     # /start, /help, cancel (последними — общие)


async def main() -> None:
    """Основная корутина: инициализация БД и запуск бота."""
    logger.info("Инициализация базы данных…")
    await create_tables()
    logger.info("Таблицы готовы")

    bot = create_bot()
    register_all_handlers(bot)

    me = await bot.get_me()
    logger.info("Бот запущен: @%s (id=%d)", me.username, me.id)
    logger.info("Polling…")

    await bot.polling(none_stop=True, interval=1, timeout=30)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
