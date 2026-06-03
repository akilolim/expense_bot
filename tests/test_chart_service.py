"""
Тесты сервиса генерации графиков (services/chart_service.py).
Проверяем, что функции возвращают корректные PNG-байты.
"""

from __future__ import annotations

from datetime import date

import pytest

from services.chart_service import (
    _no_data_image,
    generate_category_pie_chart,
    generate_daily_bar_chart,
)

# PNG-сигнатура (magic bytes)
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class TestCategoryPieChart:

    def test_returns_png_bytes_with_data(self) -> None:
        """generate_category_pie_chart возвращает PNG при наличии данных."""
        data = [
            ("Еда",         "🍔", 3500.0),
            ("Транспорт",   "🚗", 1200.0),
            ("Развлечения", "🎮", 800.0),
        ]
        result = generate_category_pie_chart(data, month=5, year=2025)

        assert isinstance(result, bytes)
        assert result[:8] == _PNG_SIGNATURE
        assert len(result) > 1000  # не пустой файл

    def test_returns_png_bytes_without_data(self) -> None:
        """Пустые данные → заглушка тоже является PNG."""
        result = generate_category_pie_chart([], month=5, year=2025)

        assert isinstance(result, bytes)
        assert result[:8] == _PNG_SIGNATURE

    def test_single_category(self) -> None:
        """Одна категория — корректный пирог."""
        data = [("Еда", "🍔", 5000.0)]
        result = generate_category_pie_chart(data, month=1, year=2025)

        assert result[:8] == _PNG_SIGNATURE

    def test_many_categories(self) -> None:
        """Много категорий — всё ещё PNG."""
        data = [(f"Кат {i}", "📦", float(100 * i)) for i in range(1, 12)]
        result = generate_category_pie_chart(data, month=12, year=2024)

        assert result[:8] == _PNG_SIGNATURE


class TestDailyBarChart:

    def test_returns_png_bytes_with_data(self) -> None:
        """generate_daily_bar_chart возвращает PNG при наличии данных."""
        data = [
            (date(2025, 5, 1),  500.0),
            (date(2025, 5, 5),  1200.0),
            (date(2025, 5, 15), 300.0),
            (date(2025, 5, 20), 2000.0),
        ]
        result = generate_daily_bar_chart(data, month=5, year=2025)

        assert isinstance(result, bytes)
        assert result[:8] == _PNG_SIGNATURE
        assert len(result) > 1000

    def test_returns_png_bytes_without_data(self) -> None:
        """Пустые данные → заглушка тоже является PNG."""
        result = generate_daily_bar_chart([], month=3, year=2025)

        assert isinstance(result, bytes)
        assert result[:8] == _PNG_SIGNATURE

    def test_single_day(self) -> None:
        """Один день — корректный столбчатый график."""
        data = [(date(2025, 4, 10), 999.0)]
        result = generate_daily_bar_chart(data, month=4, year=2025)

        assert result[:8] == _PNG_SIGNATURE

    def test_high_values(self) -> None:
        """Большие значения не ломают график."""
        data = [(date(2025, 6, i), float(i * 10_000)) for i in range(1, 20)]
        result = generate_daily_bar_chart(data, month=6, year=2025)

        assert result[:8] == _PNG_SIGNATURE


class TestNoDataImage:

    def test_no_data_image_is_png(self) -> None:
        """Вспомогательная функция _no_data_image возвращает PNG."""
        result = _no_data_image("Тестовое сообщение")

        assert result[:8] == _PNG_SIGNATURE
        assert len(result) > 500
