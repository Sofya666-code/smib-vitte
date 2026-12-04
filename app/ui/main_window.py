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
