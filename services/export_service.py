"""
Сервис экспорта расходов в CSV-формат.
Файл совместим с Excel (кодировка UTF-8 BOM, разделитель «;»).
"""

from __future__ import annotations

import csv
import io

from database.models import Expense

_MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


def generate_csv_export(
    expenses: list[Expense],
    month: int,
    year: int,
) -> bytes:
    """
    Генерирует CSV-файл со списком расходов.

    Args:
        expenses: список расходов (с загруженными категориями)
        month:    номер месяца (1–12)
        year:     год

    Returns:
        Содержимое CSV в виде bytes (UTF-8 с BOM для Excel).
    """
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")

    month_name = _MONTH_NAMES[month - 1]

    # Заголовок документа
    writer.writerow([f"Расходы за {month_name} {year}"])
    writer.writerow([])

    # Заголовки таблицы
    writer.writerow(["ID", "Дата", "Категория", "Сумма (руб.)", "Комментарий"])

    total = 0.0
    for expense in expenses:
        writer.writerow([
            expense.id,
            expense.expense_date.strftime("%d.%m.%Y"),
            expense.category.name,
            f"{expense.amount:.2f}".replace(".", ","),  # формат Excel (запятая)
            expense.comment or "",
        ])
        total += expense.amount

    # Итоговая строка
    writer.writerow([])
    writer.writerow(["", "", "ИТОГО:", f"{total:.2f}".replace(".", ","), ""])

    # UTF-8 с BOM — корректно открывается в Excel без настроек
    return output.getvalue().encode("utf-8-sig")
