"""Главное окно приложения: меню, сводка и открытие разделов."""
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from app.config import APP_NAME, APP_TITLE, BASE_DIR
from app.ui import entities
from app.ui.admin import UsersWindow
from app.ui.dialogs import (AttachmentsWindow, CabinetWindow, HelpWindow,
                            PasswordDialog, ReportDialog, RiskMatrixWindow,
                            SettingsWindow)
from app.ui.login import LoginWindow
from app.ui.widgets import PAD, TableWindow


class App:
    """Корневой объект интерфейса, хранит ссылки на базу и сессию."""

    def __init__(self, root: tk.Tk, db, services):
        self.root = root
        self.db = db
        self.services = services
        self.windows = {}
        self.tiles = {}
        root.title(f"{APP_NAME} - {APP_TITLE}")
        root.geometry("900x470")
        root.minsize(720, 440)
        style = ttk.Style(root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        self.show_login()

    # ----- вход и выход -----
    def show_login(self) -> None:
        self.root.config(menu=tk.Menu(self.root))
        for child in self.root.winfo_children():
            if not isinstance(child, tk.Menu):
                child.destroy()
        self.windows.clear()
        LoginWindow(self.root, self.services, self.on_login).pack(
            expand=True)

    def on_login(self, session) -> None:
        for child in self.root.winfo_children():
            child.destroy()
        self._build_menu()
        self._build_dashboard()

    def logout(self) -> None:
        self.services.log("Выход из системы")
        self.services.session = None
        self.show_login()

    def reports_dir(self) -> Path:
        folder = Path(self.services.setting("reports_dir", "reports"))
        return folder if folder.is_absolute() else BASE_DIR / folder

    # ----- меню -----
    def _build_menu(self) -> None:
        """Меню собирается с учетом прав роли."""
        can = self.services.session.can
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        if can("reports", "x"):
            file_menu.add_command(label="Формирование отчетов...",
                                  command=lambda: ReportDialog(self))
            file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.root.destroy)
        menu.add_cascade(label="Файл", menu=file_menu)
        if can("assets"):
            reg = tk.Menu(menu, tearoff=False)
            reg.add_command(label="Информационные активы",
                            command=lambda: self.open(entities.ASSETS))
            if can("threats"):
                reg.add_command(label="Угрозы",
                                command=lambda: self.open(entities.THREATS))
                reg.add_command(
                    label="Уязвимости",
                    command=lambda: self.open(entities.VULNERABILITIES))
            if can("departments"):
                reg.add_command(
                    label="Подразделения",
                    command=lambda: self.open(entities.DEPARTMENTS))
            menu.add_cascade(label="Реестры", menu=reg)
        if can("risks"):
            risk = tk.Menu(menu, tearoff=False)
            risk.add_command(label="Реестр рисков",
                             command=lambda: self.open(entities.RISKS))
            risk.add_command(label="Карта рисков",
                             command=lambda: self.single(
                                 "matrix", RiskMatrixWindow))
            risk.add_command(label="Меры защиты",
                             command=lambda: self.open(entities.CONTROLS))
            menu.add_cascade(label="Риски", menu=risk)
        inc = tk.Menu(menu, tearoff=False)
        inc.add_command(label="Журнал инцидентов",
                        command=self.open_incidents)
        menu.add_cascade(label="Инциденты", menu=inc)
        if can("audits"):
            aud = tk.Menu(menu, tearoff=False)
            aud.add_command(label="План аудитов",
                            command=lambda: self.open(entities.AUDITS))
            aud.add_command(label="Несоответствия",
                            command=lambda: self.open(entities.FINDINGS))
            menu.add_cascade(label="Аудит", menu=aud)
        if can("users"):
            adm = tk.Menu(menu, tearoff=False)
            adm.add_command(label="Пользователи и роли",
                            command=lambda: self.single("users",
                                                        UsersWindow))
            adm.add_command(label="Журнал действий",
                            command=lambda: self.open(entities.LOG))
            adm.add_command(label="Настройки системы",
                            command=lambda: self.single("settings",
                                                        SettingsWindow))
            menu.add_cascade(label="Администрирование", menu=adm)
        service = tk.Menu(menu, tearoff=False)
        service.add_command(label="Личный кабинет",
                            command=lambda: self.single("cabinet",
                                                        CabinetWindow))
        service.add_command(label="Сменить пароль",
                            command=lambda: PasswordDialog(self))
        service.add_command(label="Выйти из учетной записи",
                            command=self.logout)
        menu.add_cascade(label="Сервис", menu=service)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="Справка по системе",
                              command=lambda: self.single("help",
                                                          HelpWindow))
        menu.add_cascade(label="Справка", menu=help_menu)
        self.root.config(menu=menu)

    # ----- сводка -----
    def _build_dashboard(self) -> None:
        session = self.services.session
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill="both", expand=True)
        for col in range(3):
            frame.columnconfigure(col, weight=1)
        ttk.Label(frame, text=f"{session.user['full_name']} "
                  f"({session.role_name})",
                  font=("Segoe UI", 12, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        captions = [("assets", "Информационных активов"),
                    ("risks", "Рисков в реестре"),
                    ("high", "Высоких рисков"),
                    ("open_incidents", "Открытых инцидентов"),
                    ("controls", "Внедренных мер защиты"),
                    ("audits", "Запланированных аудитов")]
        if session.role == "employee":
            captions = [("open_incidents", "Мои открытые обращения")]
        for n, (key, text) in enumerate(captions):
            tile = ttk.LabelFrame(frame, text=text, padding=10)
            tile.grid(row=1 + n // 3, column=n % 3, sticky="nsew",
                      padx=5, pady=5)
            value = ttk.Label(tile, font=("Segoe UI", 22, "bold"))
            value.pack()
            self.tiles[key] = value
        quick = ttk.LabelFrame(frame, text="Быстрые действия", padding=8)
        quick.grid(row=4, column=0, columnspan=3, sticky="ew", pady=10)
        actions = [("Сообщить об инциденте", self.open_incidents),
                   ("Личный кабинет",
                    lambda: self.single("cabinet", CabinetWindow))]
        if session.can("risks"):
            actions = [("Реестр рисков",
                        lambda: self.open(entities.RISKS)),
                       ("Карта рисков",
                        lambda: self.single("matrix", RiskMatrixWindow)),
                       ("Отчеты", lambda: ReportDialog(self))] + actions
        for text, command in actions:
            ttk.Button(quick, text=text, command=command).pack(
                side="left", padx=4, **{"pady": 2})
        self.update_dashboard()

    def update_dashboard(self) -> None:
        """Обновляет числа на плитках главного окна."""
        if not self.tiles:
            return
        stats = self.services.dashboard()
        for key, label in list(self.tiles.items()):
            if label.winfo_exists():
                label.config(text=str(stats.get(key, 0)))

    # ----- открытие окон -----
    def single(self, key: str, cls) -> None:
        """Открывает окно в одном экземпляре или поднимает открытое."""
        win = self.windows.get(key)
        if win is not None and win.winfo_exists():
            win.deiconify()
            win.lift()
            return
        self.windows[key] = cls(self)

    def open(self, spec: dict) -> None:
        key = spec["title"]
        win = self.windows.get(key)
        if win is not None and win.winfo_exists():
            win.lift()
            return
        if not self.services.session.can(spec["section"]):
            messagebox.showwarning("Доступ", "Недостаточно прав")
            return
        self.windows[key] = TableWindow(self, spec)

    def open_incidents(self) -> None:
        spec = dict(entities.INCIDENTS)
        spec["extra_buttons"] = lambda win: [
            ("Вложения", lambda: self._attachments(win))]
        self.open(spec)

    def _attachments(self, win) -> None:
        incident_id = win.selected_id()
        if incident_id is not None:
            AttachmentsWindow(self, incident_id)
            win.refresh()


__all__ = ["App", "PAD"]
