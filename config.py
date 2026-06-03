"""
Конфигурация приложения.
Загружает переменные окружения из .env-файла.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR: Path = Path(__file__).parent

# ── Telegram ──────────────────────────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

# ── База данных ───────────────────────────────────────────────────────────────
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    f"sqlite+aiosqlite:///{BASE_DIR / 'expense_tracker.db'}",
)

# ── Категории расходов по умолчанию ──────────────────────────────────────────
DEFAULT_CATEGORIES: list[dict[str, str]] = [
    {"name": "Еда",           "emoji": "🍔"},
    {"name": "Транспорт",     "emoji": "🚗"},
    {"name": "Развлечения",   "emoji": "🎮"},
    {"name": "Здоровье",      "emoji": "💊"},
    {"name": "Одежда",        "emoji": "👕"},
    {"name": "ЖКХ",           "emoji": "🏠"},
    {"name": "Кафе/Рестораны","emoji": "☕"},
    {"name": "Другое",        "emoji": "📦"},
]

# ── Пороги уведомлений о бюджете (%) ─────────────────────────────────────────
BUDGET_ALERT_THRESHOLDS: list[int] = [80, 100]
