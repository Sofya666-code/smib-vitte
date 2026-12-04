"""Вспомогательные окна: карта рисков, вложения, отчеты, настройки,
личный кабинет, справка и смена пароля."""
import datetime
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app import reports
from app.config import (APP_NAME, APP_TITLE, APP_VERSION, AUTHOR,
                        ORGANIZATION)
from app.db import DatabaseError
from app.security import password_problems
from app.services import AuthError
from app.ui.widgets import PAD, ValidationError, parse_date

LEVEL_COLORS = {"Низкий": "#C6E0B4", "Средний": "#FFE699",
                "Высокий": "#F4B183"}
MAX_FILE_MB = 10


class RiskMatrixWindow(tk.Toplevel):
    """Тепловая карта рисков 5 x 5: вероятность по вертикали, ущерб по
    горизонтали, в клетках номера рисков."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Карта рисков")
        self.geometry("760x600")
        self.minsize(520, 440)
        self.mode = tk.StringVar(value="before")
        bar = ttk.Frame(self)
        bar.pack(fill="x", **PAD)
        ttk.Radiobutton(bar, text="До обработки", value="before",
                        variable=self.mode, command=self.draw).pack(
            side="left")
        ttk.Radiobutton(bar, text="После обработки (остаточный)",
                        value="after", variable=self.mode,
                        command=self.draw).pack(side="left", padx=10)
        self.canvas = tk.Canvas(self, background="white")
        self.canvas.pack(fill="both", expand=True, **PAD)
        # Перерисовка при изменении размера окна
        self.canvas.bind("<Configure>", lambda _e: self.draw())

    def _cells(self) -> dict:
        """Группирует номера рисков по клеткам матрицы."""
        cells = {}
        residual = {r["risk_id"]: (r["p"], r["i"]) for r in
                    self.app.db.query(
                        "SELECT risk_id, MIN(residual_probability) AS p, "
                        "MIN(residual_impact) AS i FROM risk_controls "
                        "GROUP BY risk_id")}
        for risk in self.app.services.risk_register():
            key = (risk["probability"], risk["impact"])
            if self.mode.get() == "after":
                key = residual.get(risk["id"], key)
            cells.setdefault(key, []).append(str(risk["id"]))
        return cells

    def draw(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        left, bottom = 90, 60
        size = max(40, min((width - left - 20) // 5,
                           (height - bottom - 20) // 5))
        cells = self._cells()
        for p in range(1, 6):
            for i in range(1, 6):
                x0 = left + (i - 1) * size
                y0 = 10 + (5 - p) * size
                level = self.app.services.risk_level(p * i)
                canvas.create_rectangle(x0, y0, x0 + size, y0 + size,
                                        fill=LEVEL_COLORS[level],
                                        outline="#555")
                ids = cells.get((p, i))
                if ids:
                    canvas.create_text(x0 + size / 2, y0 + size / 2,
                                       text=", ".join(ids),
                                       width=size - 6,
                                       font=("Segoe UI", 10, "bold"))
            canvas.create_text(left - 14, 10 + (5 - p) * size + size / 2,
                               text=str(p))
        for i in range(1, 6):
            canvas.create_text(left + (i - 1) * size + size / 2,
                               20 + 5 * size, text=str(i))
        canvas.create_text(left + 2.5 * size, 42 + 5 * size,
                           text="Ущерб")
        canvas.create_text(30, 10 + 2.5 * size, text="Вероятность",
                           angle=90)
