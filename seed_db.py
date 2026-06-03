"""Seed script — fills the database with sample expenses for demo/testing."""

import sqlite3
from datetime import date, timedelta
import random

DB_PATH = "expense_tracker.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# ── check existing data ────────────────────────────────────────────────────────
tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print("Tables:", [t[0] for t in tables])

users = cur.execute("SELECT id, telegram_id, first_name FROM users").fetchall()
print("Users:", users)

if not users:
    print("No users found. Start the bot once with /start to create a user, then re-run this script.")
    conn.close()
    exit(0)

user_id = users[0][0]
print(f"Seeding for user_id={user_id}")

# ── fetch categories ───────────────────────────────────────────────────────────
cats = cur.execute(
    "SELECT id, name FROM categories WHERE user_id=? OR is_default=1", (user_id,)
).fetchall()
print("Categories:", cats)

if not cats:
    print("No categories. They should be created on /start.")
    conn.close()
    exit(0)

cat_map = {name: cid for cid, name in cats}
print("Category map:", cat_map)

# ── build sample expenses ──────────────────────────────────────────────────────
today = date.today()

# Spread expenses across the current month and last month
expenses = []

def day(offset: int) -> str:
    return (today - timedelta(days=offset)).isoformat()

sample_data = [
    # (days_ago, category_name, amount, comment)
    (0,  "Еда",           320.0,   "Продукты в Пятёрочке"),
    (0,  "Транспорт",      55.0,   "Метро"),
    (1,  "Кафе/Рестораны", 480.0,  "Обед с коллегами"),
    (1,  "Еда",            210.0,  "Хлеб, молоко"),
    (2,  "Транспорт",      120.0,  "Такси"),
    (2,  "Развлечения",    350.0,  "Кино"),
    (3,  "Здоровье",       890.0,  "Аптека"),
    (4,  "Еда",            540.0,  "Супермаркет"),
    (4,  "ЖКХ",           2800.0,  "Коммунальные услуги"),
    (5,  "Транспорт",       55.0,  "Метро"),
    (5,  "Кафе/Рестораны", 250.0,  "Кофе и завтрак"),
    (6,  "Одежда",        1500.0,  "Джинсы"),
    (7,  "Еда",            430.0,  "Продукты"),
    (7,  "Развлечения",    199.0,  "Подписка на стриминг"),
    (8,  "Транспорт",      110.0,  "Автобус"),
    (9,  "Здоровье",       350.0,  "Витамины"),
    (10, "Еда",            670.0,  "Большая закупка"),
    (11, "Кафе/Рестораны", 780.0,  "Ужин в ресторане"),
    (12, "Транспорт",       55.0,  "Метро"),
    (13, "Другое",         200.0,  "Канцтовары"),
    (14, "Еда",            290.0,  "Фрукты и овощи"),
    (15, "ЖКХ",            850.0,  "Интернет + телефон"),
    (16, "Развлечения",    600.0,  "Боулинг с друзьями"),
    (17, "Одежда",         800.0,  "Кроссовки"),
    (18, "Еда",            510.0,  "Продукты"),
    (20, "Транспорт",      320.0,  "Заправка"),
    (22, "Здоровье",      1200.0,  "Анализы в клинике"),
    (24, "Кафе/Рестораны", 340.0,  "Бизнес-ланч"),
    (26, "Еда",            480.0,  "Продукты"),
    (28, "Другое",         150.0,  "Подарок"),
]

inserted = 0
skipped = 0
for days_ago, cat_name, amount, comment in sample_data:
    exp_date = (today - timedelta(days=days_ago)).isoformat()
    if cat_name not in cat_map:
        # fallback to first available category
        cid = cats[0][0]
        print(f"  Warning: category '{cat_name}' not found, using fallback")
    else:
        cid = cat_map[cat_name]
    cur.execute(
        "INSERT INTO expenses (user_id, category_id, amount, comment, expense_date) VALUES (?, ?, ?, ?, ?)",
        (user_id, cid, amount, comment, exp_date),
    )
    inserted += 1

# ── set a budget for current month ────────────────────────────────────────────
month, year = today.month, today.year
existing_budget = cur.execute(
    "SELECT id FROM budgets WHERE user_id=? AND month=? AND year=?",
    (user_id, month, year),
).fetchone()

if not existing_budget:
    cur.execute(
        "INSERT INTO budgets (user_id, amount, month, year) VALUES (?, ?, ?, ?)",
        (user_id, 15000.0, month, year),
    )
    print(f"Budget set: 15000 for {month}/{year}")
else:
    print(f"Budget already exists for {month}/{year}, skipping")

conn.commit()
conn.close()

print(f"\nDone. Inserted {inserted} expenses.")
