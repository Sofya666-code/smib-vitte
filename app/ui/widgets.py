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


class EditDialog(tk.Toplevel):
    """Модальное окно добавления или изменения записи.

    fields - список словарей: name, label, kind (text, memo, int, money,
    date, choice, fk), required, min, max, options, sql.
    """

    def __init__(self, master, app, title: str, fields: list,
                 values: dict = None):
        super().__init__(master)
        self.app = app
        self.fields = fields
        self.result = None
        self.widgets = {}
        self.lookups = {}
        self.title(title)
        self.transient(master)
        self.columnconfigure(1, weight=1)
        values = values or {}
        for row, field in enumerate(fields):
            ttk.Label(self, text=field["label"] + (
                " *" if field.get("required") else "")).grid(
                row=row, column=0, sticky="w", **PAD)
            widget = self._make_widget(field, values.get(field["name"]))
            sticky = "nsew" if field["kind"] == "memo" else "ew"
            widget.grid(row=row, column=1, sticky=sticky, **PAD)
            if field["kind"] == "memo":
                self.rowconfigure(row, weight=1)
            self.widgets[field["name"]] = widget
        buttons = ttk.Frame(self)
        buttons.grid(row=len(fields), column=0, columnspan=2,
                     sticky="e", **PAD)
        ttk.Button(buttons, text="Сохранить",
                   command=self._on_save).pack(side="left", padx=4)
        ttk.Button(buttons, text="Отмена",
                   command=self.destroy).pack(side="left")
        self.bind("<Return>", lambda _e: self._on_save())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.minsize(480, 60 + 34 * len(fields))
        self.grab_set()

    def _make_widget(self, field: dict, value):
        """Создает поле ввода нужного типа и заполняет значение."""
        kind = field["kind"]
        if kind == "memo":
            widget = tk.Text(self, height=4, width=50, wrap="word")
            if value:
                widget.insert("1.0", str(value))
            return widget
        if kind in ("choice", "fk"):
            if kind == "fk":
                rows = self.app.db.query(field["sql"])
                pairs = [(r["id"], str(r["title"])) for r in rows]
                self.lookups[field["name"]] = pairs
                options = [title for _id, title in pairs]
                current = next((t for i, t in pairs if i == value), "")
            else:
                options = field["options"]
                current = "" if value is None else str(value)
            widget = ttk.Combobox(self, values=options, state="readonly",
                                  width=48)
            widget.set(current)
            return widget
        widget = ttk.Entry(self, width=50)
        if value is not None:
            if kind == "date" and value:
                value = datetime.date.fromisoformat(
                    str(value)[:10]).strftime("%d.%m.%Y")
            widget.insert(0, str(value))
        return widget
