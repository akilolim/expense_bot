"""
FSM-состояния бота (конечный автомат).
Используются для пошаговых диалогов (добавление расхода, установка бюджета).
"""

from telebot.asyncio_handler_backends import State, StatesGroup


class ExpenseStates(StatesGroup):
    """Состояния при добавлении нового расхода."""

    waiting_category = State()   # ожидаем выбора категории
    waiting_amount   = State()   # ожидаем ввода суммы
    waiting_comment  = State()   # ожидаем комментария (необязательно)


class BudgetStates(StatesGroup):
    """Состояния при установке бюджета."""

    waiting_amount = State()     # ожидаем ввода лимита
