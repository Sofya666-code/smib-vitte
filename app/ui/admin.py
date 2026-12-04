"""Панель администратора: учетные записи и роли пользователей."""
import secrets
import tkinter as tk
from tkinter import messagebox, ttk

from app.db import DatabaseError
from app.security import hash_password, password_problems
from app.ui.entities import FK_DEPARTMENTS
from app.ui.widgets import PAD, EditDialog

ROLE_SQL = "SELECT id, name AS title FROM roles ORDER BY id"

USER_FIELDS = [
    {"name": "login", "label": "Логин", "kind": "text", "required": True},
    {"name": "full_name", "label": "ФИО", "kind": "text",
     "required": True},
    {"name": "position", "label": "Должность", "kind": "text"},
    {"name": "email", "label": "Электронная почта", "kind": "text"},
    {"name": "department_id", "label": "Подразделение", "kind": "fk",
     "sql": FK_DEPARTMENTS},
    {"name": "role_id", "label": "Роль", "kind": "fk", "sql": ROLE_SQL,
     "required": True},
]


class UsersWindow(tk.Toplevel):
    """Управление пользователями доступно только администратору."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Панель администратора: пользователи")
        self.geometry("1040x480")
        self.minsize(760, 320)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        bar = ttk.Frame(self)
        bar.grid(row=0, column=0, sticky="ew", **PAD)
        for text, command in (("Новый пользователь", self.add),
                              ("Изменить", self.edit),
                              ("Сбросить пароль", self.reset_password),
                              ("Блокировать / разблокировать",
                               self.toggle_active),
                              ("Матрица доступа", self.show_matrix)):
            ttk.Button(bar, text=text, command=command).pack(
                side="left", padx=2)
        columns = (("id", "№", 40), ("login", "Логин", 100),
                   ("full_name", "ФИО", 230), ("role", "Роль", 130),
                   ("dept", "Подразделение", 240),
                   ("state", "Состояние", 110),
                   ("failed_attempts", "Ошибок входа", 90))
        self.tree = ttk.Treeview(self, columns=[c[0] for c in columns],
                                 show="headings")
        for key, text, width in columns:
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, stretch=True)
        self.tree.tag_configure("blocked", foreground="#A00000")
        self.tree.grid(row=1, column=0, sticky="nsew", **PAD)
        self.refresh()

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        rows = self.app.db.query(
            "SELECT u.id, u.login, u.full_name, r.name AS role, "
            "d.name AS dept, u.is_active, u.failed_attempts FROM users u "
            "JOIN roles r ON r.id = u.role_id LEFT JOIN departments d "
            "ON d.id = u.department_id ORDER BY u.id")
        for row in rows:
            state = "Активен" if row["is_active"] else "Заблокирован"
            self.tree.insert(
                "", "end", iid=str(row["id"]),
                values=(row["id"], row["login"], row["full_name"],
                        row["role"], row["dept"] or "", state,
                        row["failed_attempts"]),
                tags=() if row["is_active"] else ("blocked",))

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Пользователи", "Выберите пользователя",
                                parent=self)
            return None
        return int(sel[0])

    def add(self) -> None:
        dlg = EditDialog(self, self.app, "Новый пользователь", USER_FIELDS)
        self.wait_window(dlg)
        if dlg.result is None:
            return
        # Временный пароль выдается администратором лично пользователю
        password = "Tmp" + secrets.token_hex(4) + "!1"
        data = dlg.result
        try:
            self.app.db.execute(
                "INSERT INTO users (login, password_hash, full_name, "
                "position, email, department_id, role_id, is_active, "
                "failed_attempts, created_at) VALUES "
                "(?, ?, ?, ?, ?, ?, ?, 1, 0, CURRENT_DATE)",
                (data["login"], hash_password(password), data["full_name"],
                 data["position"], data["email"], data["department_id"],
                 data["role_id"]))
        except DatabaseError as exc:
            messagebox.showerror("Ошибка", str(exc), parent=self)
            return
        self.app.services.log("Создание пользователя", data["login"])
        messagebox.showinfo("Пользователь создан",
                            f"Временный пароль: {password}\nПередайте его "
                            "пользователю лично.", parent=self)
        self.refresh()

    def edit(self) -> None:
        user_id = self._selected()
        if user_id is None:
            return
        record = self.app.db.query("SELECT * FROM users WHERE id = ?",
                                   (user_id,))[0]
        dlg = EditDialog(self, self.app, "Изменение пользователя",
                         USER_FIELDS, record)
        self.wait_window(dlg)
        if dlg.result is None:
            return
        if user_id == self.app.services.session.user_id:
            admin_role = self.app.db.scalar(
                "SELECT id FROM roles WHERE code = 'admin'")
            if dlg.result["role_id"] != admin_role:
                messagebox.showwarning("Пользователи", "Нельзя снять роль "
                                       "администратора с самого себя",
                                       parent=self)
                return
        sets = ", ".join(f"{k} = ?" for k in dlg.result)
        try:
            self.app.db.execute(f"UPDATE users SET {sets} WHERE id = ?",
                                list(dlg.result.values()) + [user_id])
        except DatabaseError as exc:
            messagebox.showerror("Ошибка", str(exc), parent=self)
            return
        self.app.services.log("Изменение пользователя", str(user_id))
        self.refresh()

    def reset_password(self) -> None:
        user_id = self._selected()
        if user_id is None:
            return
        password = "Tmp" + secrets.token_hex(4) + "!1"
        assert not password_problems(password)
        self.app.db.execute("UPDATE users SET password_hash = ?, "
                            "failed_attempts = 0, is_active = 1 "
                            "WHERE id = ?",
                            (hash_password(password), user_id))
        self.app.services.log("Сброс пароля", str(user_id))
        messagebox.showinfo("Сброс пароля", f"Новый временный пароль: "
                            f"{password}", parent=self)
        self.refresh()

    def toggle_active(self) -> None:
        user_id = self._selected()
        if user_id is None:
            return
        if user_id == self.app.services.session.user_id:
            messagebox.showwarning("Пользователи", "Нельзя заблокировать "
                                   "собственную учетную запись",
                                   parent=self)
            return
        self.app.db.execute("UPDATE users SET is_active = 1 - is_active, "
                            "failed_attempts = 0 WHERE id = ?", (user_id,))
        self.app.services.log("Блокировка/разблокировка", str(user_id))
        self.refresh()

    def show_matrix(self) -> None:
        """Отображает матрицу доступа ролей к разделам."""
        from app.security import ACCESS_MATRIX, ROLE_NAMES
        win = tk.Toplevel(self)
        win.title("Матрица доступа ролей")
        sections = sorted({s for m in ACCESS_MATRIX.values() for s in m})
        tree = ttk.Treeview(win, columns=["section"] + list(ACCESS_MATRIX),
                            show="headings", height=len(sections))
        tree.heading("section", text="Раздел")
        for role in ACCESS_MATRIX:
            tree.heading(role, text=ROLE_NAMES[role])
            tree.column(role, width=130, anchor="center")
        for section in sections:
            tree.insert("", "end", values=[section] + [
                ACCESS_MATRIX[r].get(section, "-")
                for r in ACCESS_MATRIX])
        tree.pack(fill="both", expand=True, **PAD)
        ttk.Label(win, text="r - просмотр, w - изменение, d - удаление, "
                  "x - выгрузка").pack(**PAD)
