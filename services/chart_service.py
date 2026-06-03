"""
Сервис генерации графиков расходов с помощью matplotlib.
Возвращает PNG-изображения в виде bytes (для отправки в Telegram).
"""

from __future__ import annotations

import io
from datetime import date

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")  # Не-интерактивный бэкенд (без GUI)

_MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]

# Тёмная цветовая схема
_BG_COLOR   = "#1e1e2e"
_PANEL_COLOR = "#2a2a3e"
_TEXT_COLOR  = "#cdd6f4"
_ACCENT      = "#89b4fa"


def generate_category_pie_chart(
    data: list[tuple[str, str, float]],
    month: int,
    year: int,
) -> bytes:
    """
    Генерирует круговую диаграмму расходов по категориям.

    Args:
        data:  список (name, emoji, total_amount)
        month: номер месяца (1–12)
        year:  год

    Returns:
        PNG в виде bytes.
    """
    if not data:
        return _no_data_image("За этот месяц расходов нет")

    labels = [name for name, _, _ in data]
    amounts = [amount for _, _, amount in data]
    total = sum(amounts)

    colors = plt.cm.tab10(np.linspace(0, 0.9, len(labels)))

    fig, ax = plt.subplots(figsize=(10, 7))
    fig.patch.set_facecolor(_BG_COLOR)
    ax.set_facecolor(_BG_COLOR)

    wedges, texts, autotexts = ax.pie(
        amounts,
        labels=None,
        colors=colors,
        autopct=lambda pct: f"{pct:.1f}%",
        startangle=140,
        pctdistance=0.82,
        wedgeprops=dict(width=0.55, edgecolor=_BG_COLOR, linewidth=2),
    )

    for autotext in autotexts:
        autotext.set_color(_TEXT_COLOR)
        autotext.set_fontsize(9)

    # Легенда
    legend_labels = [f"{lbl}  —  {amt:,.0f} ₽" for lbl, amt in zip(labels, amounts)]
    ax.legend(
        wedges,
        legend_labels,
        loc="center left",
        bbox_to_anchor=(1.0, 0.5),
        fontsize=10,
        facecolor=_PANEL_COLOR,
        edgecolor="#555577",
        labelcolor=_TEXT_COLOR,
    )

    ax.set_title(
        f"Расходы по категориям\n{_MONTH_NAMES[month - 1]} {year}  •  Итого: {total:,.0f} ₽",
        color=_TEXT_COLOR,
        fontsize=13,
        fontweight="bold",
        pad=20,
    )

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=_BG_COLOR)
    buf.seek(0)
    plt.close(fig)
    return buf.getvalue()


def generate_daily_bar_chart(
    data: list[tuple[date, float]],
    month: int,
    year: int,
) -> bytes:
    """
    Генерирует столбчатую диаграмму расходов по дням.

    Args:
        data:  список (expense_date, total_amount)
        month: номер месяца (1–12)
        year:  год

    Returns:
        PNG в виде bytes.
    """
    if not data:
        return _no_data_image("За этот месяц расходов нет")

    dates  = [d.strftime("%d.%m") for d, _ in data]
    amounts = [amount for _, amount in data]
    total  = sum(amounts)
    avg    = total / len(amounts)

    fig_width = max(10, len(dates) * 0.7)
    fig, ax = plt.subplots(figsize=(fig_width, 6))
    fig.patch.set_facecolor(_BG_COLOR)
    ax.set_facecolor(_PANEL_COLOR)

    bar_colors = [
        "#f38ba8" if a > avg * 1.5 else _ACCENT
        for a in amounts
    ]

    bars = ax.bar(dates, amounts, color=bar_colors, edgecolor=_BG_COLOR, linewidth=0.8, width=0.65)

    # Подписи над столбцами
    for bar, amount in zip(bars, amounts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(amounts) * 0.015,
            f"{amount:,.0f}",
            ha="center", va="bottom",
            color=_TEXT_COLOR, fontsize=8,
        )

    # Линия среднего
    ax.axhline(avg, color="#fab387", linestyle="--", linewidth=1.2, label=f"Среднее: {avg:,.0f} ₽")
    ax.legend(facecolor=_PANEL_COLOR, edgecolor="#555577", labelcolor=_TEXT_COLOR, fontsize=9)

    ax.set_xlabel("Дата", color=_TEXT_COLOR, fontsize=11)
    ax.set_ylabel("Сумма (₽)", color=_TEXT_COLOR, fontsize=11)
    ax.tick_params(axis="both", colors=_TEXT_COLOR, rotation=45)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    for spine in ["bottom", "left"]:
        ax.spines[spine].set_color("#555577")
    ax.yaxis.grid(True, color="#444466", linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    ax.set_title(
        f"Расходы по дням\n{_MONTH_NAMES[month - 1]} {year}  •  Итого: {total:,.0f} ₽",
        color=_TEXT_COLOR,
        fontsize=13,
        fontweight="bold",
        pad=15,
    )

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=_BG_COLOR)
    buf.seek(0)
    plt.close(fig)
    return buf.getvalue()


def _no_data_image(message: str) -> bytes:
    """Заглушка: изображение с текстом 'нет данных'."""
    fig, ax = plt.subplots(figsize=(8, 4))
    fig.patch.set_facecolor(_BG_COLOR)
    ax.set_facecolor(_BG_COLOR)
    ax.text(
        0.5, 0.5, message,
        ha="center", va="center",
        color=_TEXT_COLOR, fontsize=16,
        transform=ax.transAxes,
    )
    ax.axis("off")
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor=_BG_COLOR)
    buf.seek(0)
    plt.close(fig)
    return buf.getvalue()
