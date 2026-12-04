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


class AttachmentsWindow(tk.Toplevel):
    """Файлы-доказательства к инциденту: загрузка с диска и выгрузка."""

    def __init__(self, app, incident_id: int):
        super().__init__(app.root)
        self.app = app
        self.incident_id = incident_id
        self.title(f"Вложения к инциденту №{incident_id}")
        self.geometry("620x320")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.listbox = tk.Listbox(self)
        self.listbox.grid(row=0, column=0, sticky="nsew", **PAD)
        bar = ttk.Frame(self)
        bar.grid(row=1, column=0, sticky="e", **PAD)
        ttk.Button(bar, text="Загрузить файл...",
                   command=self.upload).pack(side="left", padx=3)
        ttk.Button(bar, text="Сохранить на диск...",
                   command=self.download).pack(side="left", padx=3)
        self.refresh()

    def refresh(self) -> None:
        self.files = self.app.db.query(
            "SELECT id, file_name, uploaded_at FROM attachments "
            "WHERE incident_id = ? ORDER BY id", (self.incident_id,))
        self.listbox.delete(0, "end")
        for f in self.files:
            self.listbox.insert("end", f"{f['file_name']}  "
                                       f"({f['uploaded_at']})")

    def upload(self) -> None:
        """Чтение файла из файловой системы и запись в базу."""
        name = filedialog.askopenfilename(
            parent=self, title="Выберите файл",
            filetypes=[("Документы и снимки", "*.pdf *.docx *.xlsx *.txt "
                        "*.png *.jpg *.log"), ("Все файлы", "*.*")])
        if not name:
            return
        path = Path(name)
        if path.stat().st_size > MAX_FILE_MB * 1024 * 1024:
            messagebox.showwarning("Загрузка", f"Файл больше "
                                   f"{MAX_FILE_MB} МБ", parent=self)
            return
        self.app.db.execute(
            "INSERT INTO attachments (incident_id, file_name, file_data, "
            "uploaded_by, uploaded_at) VALUES (?, ?, ?, ?, ?)",
            (self.incident_id, path.name, path.read_bytes(),
             self.app.services.session.user_id,
             datetime.date.today().isoformat()))
        self.app.services.log("Загрузка файла", path.name)
        self.refresh()

    def download(self) -> None:
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("Вложения", "Выберите файл в списке",
                                parent=self)
            return
        item = self.files[sel[0]]
        target = filedialog.asksaveasfilename(
            parent=self, initialfile=item["file_name"])
        if target:
            data = self.app.db.scalar("SELECT file_data FROM attachments "
                                      "WHERE id = ?", (item["id"],))
            Path(target).write_bytes(bytes(data))


class ReportDialog(tk.Toplevel):
    """Выбор вида отчета и периода, формирование файла."""

    KINDS = ["Реестр рисков (Excel)", "Отчет об инцидентах (Word)",
             "Сводный отчет о состоянии СМИБ (Word)"]

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Формирование отчетов")
        self.resizable(True, False)
        self.columnconfigure(1, weight=1)
        ttk.Label(self, text="Вид отчета").grid(row=0, column=0,
                                                sticky="w", **PAD)
        self.kind = ttk.Combobox(self, values=self.KINDS, state="readonly",
                                 width=42)
        self.kind.current(0)
        self.kind.grid(row=0, column=1, sticky="ew", **PAD)
        today = datetime.date.today()
        ttk.Label(self, text="Период с").grid(row=1, column=0,
                                              sticky="w", **PAD)
        self.date_from = ttk.Entry(self)
        self.date_from.insert(0, today.replace(day=1).strftime("%d.%m.%Y"))
        self.date_from.grid(row=1, column=1, sticky="ew", **PAD)
        ttk.Label(self, text="по").grid(row=2, column=0, sticky="w", **PAD)
        self.date_to = ttk.Entry(self)
        self.date_to.insert(0, today.strftime("%d.%m.%Y"))
        self.date_to.grid(row=2, column=1, sticky="ew", **PAD)
        ttk.Button(self, text="Сформировать", command=self.build).grid(
            row=3, column=1, sticky="e", **PAD)
        self.transient(app.root)
        self.grab_set()

    def build(self) -> None:
        try:
            start = parse_date(self.date_from.get())
            end = parse_date(self.date_to.get())
        except ValidationError as exc:
            messagebox.showwarning("Период", str(exc), parent=self)
            return
        if start > end:
            messagebox.showwarning("Период", "Начало периода позже его "
                                   "окончания", parent=self)
            return
        folder = self.app.reports_dir()
        kind = self.kind.current()
        if kind == 0:
            path = reports.export_risk_register(self.app.services, folder)
        elif kind == 1:
            path = reports.export_incident_report(self.app.services, start,
                                                  end, folder)
        else:
            path = reports.export_smib_summary(self.app.services, folder)
        messagebox.showinfo("Отчет готов", f"Файл сохранен:\n{path}",
                            parent=self)


class SettingsWindow(tk.Toplevel):
    """Панель настроек системы (только администратор)."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Настройки системы")
        self.columnconfigure(1, weight=1)
        self.entries = {}
        rows = app.db.query("SELECT key, value, description FROM settings "
                            "ORDER BY key")
        for n, row in enumerate(rows):
            ttk.Label(self, text=row["description"]).grid(
                row=n, column=0, sticky="w", **PAD)
            entry = ttk.Entry(self, width=46)
            entry.insert(0, row["value"])
            entry.grid(row=n, column=1, sticky="ew", **PAD)
            self.entries[row["key"]] = entry
        ttk.Button(self, text="Сохранить", command=self.save).grid(
            row=len(rows), column=1, sticky="e", **PAD)

    def save(self) -> None:
        values = {k: e.get().strip() for k, e in self.entries.items()}
        numeric = ("low_max", "medium_max", "min_password", "max_attempts",
                   "audit_period")
        for key in numeric:
            if key in values and not values[key].isdigit():
                messagebox.showwarning("Настройки", "Числовые параметры "
                                       "должны быть целыми числами",
                                       parent=self)
                return
        if int(values["low_max"]) >= int(values["medium_max"]):
            messagebox.showwarning("Настройки", "Граница низкого риска "
                                   "должна быть меньше границы среднего",
                                   parent=self)
            return
        for key, value in values.items():
            self.app.services.save_setting(key, value)
        self.app.update_dashboard()
        messagebox.showinfo("Настройки", "Настройки сохранены",
                            parent=self)


class PasswordDialog(tk.Toplevel):
    """Смена собственного пароля с проверкой парольной политики."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Смена пароля")
        self.columnconfigure(1, weight=1)
        self.fields = []
        for n, label in enumerate(["Текущий пароль", "Новый пароль",
                                   "Повтор нового пароля"]):
            ttk.Label(self, text=label).grid(row=n, column=0, sticky="w",
                                             **PAD)
            entry = ttk.Entry(self, show="*", width=30)
            entry.grid(row=n, column=1, sticky="ew", **PAD)
            self.fields.append(entry)
        ttk.Button(self, text="Сменить", command=self.save).grid(
            row=3, column=1, sticky="e", **PAD)
        self.transient(app.root)
        self.grab_set()

    def save(self) -> None:
        old, new, repeat = (f.get() for f in self.fields)
        if new != repeat:
            messagebox.showwarning("Пароль", "Новые пароли не совпадают",
                                   parent=self)
            return
        min_len = self.app.services.setting_int("min_password", 8)
        problems = password_problems(new, min_len)
        if problems:
            messagebox.showwarning("Пароль", "Пароль должен содержать: "
                                   + ", ".join(problems), parent=self)
            return
        try:
            self.app.services.change_password(old, new)
        except AuthError as exc:
            messagebox.showerror("Пароль", str(exc), parent=self)
            return
        messagebox.showinfo("Пароль", "Пароль изменен", parent=self)
        self.destroy()


class CabinetWindow(tk.Toplevel):
    """Личный кабинет: профиль, свои обращения, смена пароля."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        session = app.services.session
        self.title("Личный кабинет")
        self.geometry("720x460")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        user = app.db.query(
            "SELECT u.full_name, u.login, u.position, u.email, "
            "d.name AS dept FROM users u LEFT JOIN departments d "
            "ON d.id = u.department_id WHERE u.id = ?",
            (session.user_id,))[0]
        box = ttk.LabelFrame(self, text="Профиль")
        box.grid(row=0, column=0, sticky="ew", **PAD)
        info = [("ФИО", user["full_name"]), ("Логин", user["login"]),
                ("Роль", session.role_name),
                ("Должность", user["position"] or "-"),
                ("Подразделение", user["dept"] or "-"),
                ("Почта", user["email"] or "-")]
        for n, (label, value) in enumerate(info):
            ttk.Label(box, text=label + ":").grid(row=n, column=0,
                                                  sticky="w", padx=6)
            ttk.Label(box, text=value).grid(row=n, column=1, sticky="w")
        ttk.Label(self, text="Мои сообщения об инцидентах").grid(
            row=1, column=0, sticky="w", **PAD)
        tree = ttk.Treeview(self, columns=("d", "t", "s"),
                            show="headings", height=6)
        for key, text, width in (("d", "Дата", 90), ("t", "Инцидент", 420),
                                 ("s", "Статус", 120)):
            tree.heading(key, text=text)
            tree.column(key, width=width, stretch=True)
        tree.grid(row=2, column=0, sticky="nsew", **PAD)
        for row in app.db.query(
                "SELECT detected_at, title, status FROM incidents "
                "WHERE reported_by = ? ORDER BY detected_at DESC",
                (session.user_id,)):
            tree.insert("", "end", values=(row["detected_at"],
                                           row["title"], row["status"]))
        bar = ttk.Frame(self)
        bar.grid(row=3, column=0, sticky="e", **PAD)
        ttk.Button(bar, text="Сообщить об инциденте",
                   command=app.open_incidents).pack(side="left", padx=3)
        ttk.Button(bar, text="Сменить пароль",
                   command=lambda: PasswordDialog(app)).pack(side="left")


class HelpWindow(tk.Toplevel):
    """Справка по системе с указанием автора разработки."""

    TEXT = (
        "{title}\nВерсия {version}\n\n"
        "Назначение: учет информационных активов, угроз и уязвимостей, "
        "оценка рисков информационной безопасности по шкале "
        "«вероятность x ущерб», выбор мер защиты по ГОСТ Р ИСО/МЭК "
        "27002-2021, регистрация инцидентов и планирование внутренних "
        "аудитов СМИБ.\n\n"
        "Роли:\n"
        "  Администратор - пользователи, настройки, журнал действий;\n"
        "  Специалист по ИБ - реестры, риски, инциденты, аудиты, отчеты;\n"
        "  Сотрудник - сообщение об инцидентах и личный кабинет.\n\n"
        "Уровень риска: Риск = Вероятность x Ущерб (от 1 до 25). Границы "
        "уровней задаются в настройках.\n\n"
        "Горячие клавиши: Enter - сохранить в форме, Esc - закрыть форму, "
        "двойной щелчок по строке - изменить запись.\n\n"
        "Организация: {org}\n"
        "Разработчик: {author}, 09.03.03 «Прикладная информатика», "
        "профиль «Кибербезопасность цифрового предприятия»."
    )

    def __init__(self, app):
        super().__init__(app.root)
        self.title(f"Справка - {APP_NAME}")
        self.geometry("640x460")
        text = tk.Text(self, wrap="word", padx=10, pady=10)
        text.insert("1.0", self.TEXT.format(
            title=APP_TITLE, version=APP_VERSION, org=ORGANIZATION,
            author=AUTHOR))
        text.config(state="disabled")
        text.pack(fill="both", expand=True)


def safe_call(parent, func, *args):
    """Выполняет действие и показывает ошибку базы данных окном."""
    try:
        return func(*args)
    except DatabaseError as exc:
        messagebox.showerror("Ошибка", str(exc), parent=parent)
        return None
