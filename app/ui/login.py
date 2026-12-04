"""Окно входа в систему."""
import tkinter as tk
from tkinter import messagebox, ttk

from app.config import APP_NAME, APP_TITLE
from app.services import AuthError


class LoginWindow(ttk.Frame):
    """Форма ввода логина и пароля в главном окне до входа."""

    def __init__(self, master, services, on_success):
        super().__init__(master, padding=24)
        self.services = services
        self.on_success = on_success
        self.columnconfigure(1, weight=1)
        ttk.Label(self, text=APP_NAME, font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 4))
        ttk.Label(self, text=APP_TITLE, wraplength=360,
                  justify="center").grid(row=1, column=0, columnspan=2,
                                         pady=(0, 16))
        ttk.Label(self, text="Логин").grid(row=2, column=0, sticky="w",
                                           pady=4)
        self.login = ttk.Entry(self, width=30)
        self.login.grid(row=2, column=1, sticky="ew", pady=4)
        ttk.Label(self, text="Пароль").grid(row=3, column=0, sticky="w",
                                            pady=4)
        self.password = ttk.Entry(self, width=30, show="*")
        self.password.grid(row=3, column=1, sticky="ew", pady=4)
        self.show = tk.BooleanVar(value=False)
        ttk.Checkbutton(self, text="Показать пароль", variable=self.show,
                        command=self._toggle).grid(row=4, column=1,
                                                   sticky="w")
        ttk.Button(self, text="Войти", command=self._submit).grid(
            row=5, column=0, columnspan=2, pady=(14, 0), sticky="ew")
        self.login.focus_set()
        master.bind("<Return>", lambda _e: self._submit())

    def _toggle(self) -> None:
        self.password.config(show="" if self.show.get() else "*")

    def _submit(self) -> None:
        """Проверка заполнения и попытка входа."""
        login = self.login.get().strip()
        password = self.password.get()
        if not login or not password:
            messagebox.showwarning("Вход", "Введите логин и пароль")
            return
        try:
            session = self.services.login(login, password)
        except AuthError as exc:
            messagebox.showerror("Вход не выполнен", str(exc))
            self.password.delete(0, "end")
            return
        self.master.unbind("<Return>")
        self.on_success(session)
