"""Общие элементы интерфейса: окно-таблица и диалог редактирования.

Окна реестров (активы, угрозы, риски и др.) строятся по описанию
полей из модуля entities.py, поэтому проверка ввода, поиск, выгрузка
в Excel и права доступа реализованы здесь один раз для всех окон.
"""
import datetime
import tkinter as tk
from tkinter import messagebox, ttk

from app.db import DatabaseError

PAD = {"padx": 6, "pady": 4}


class ValidationError(Exception):
    """Ошибка проверки данных, введенных пользователем."""


def parse_date(text: str) -> str:
    """Проверяет дату в формате ГГГГ-ММ-ДД или ДД.ММ.ГГГГ."""
    text = text.strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValidationError("дата должна быть в виде ДД.ММ.ГГГГ")
