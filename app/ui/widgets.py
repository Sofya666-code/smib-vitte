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

    def _read(self, field: dict):
        """Читает и проверяет значение одного поля."""
        widget = self.widgets[field["name"]]
        kind = field["kind"]
        if kind == "memo":
            text = widget.get("1.0", "end").strip()
        else:
            text = widget.get().strip()
        if not text:
            if field.get("required"):
                raise ValidationError("поле обязательно для заполнения")
            return None
        if kind == "int":
            if not text.lstrip("-").isdigit():
                raise ValidationError("нужно целое число")
            number = int(text)
            low, high = field.get("min"), field.get("max")
            if (low is not None and number < low) or (
                    high is not None and number > high):
                raise ValidationError(f"допустимо от {low} до {high}")
            return number
        if kind == "money":
            try:
                number = float(text.replace(",", ".").replace(" ", ""))
            except ValueError as exc:
                raise ValidationError("нужно число, например 15000") \
                    from exc
            if number < 0:
                raise ValidationError("сумма не может быть меньше нуля")
            return round(number, 2)
        if kind == "date":
            return parse_date(text)
        if kind == "fk":
            pairs = self.lookups[field["name"]]
            return next(i for i, t in pairs if t == text)
        if len(text) > field.get("max_len", 250) and kind != "memo":
            raise ValidationError("слишком длинное значение")
        return text

    def _on_save(self) -> None:
        """Проверяет все поля и закрывает окно при успехе."""
        data = {}
        for field in self.fields:
            try:
                data[field["name"]] = self._read(field)
            except ValidationError as exc:
                messagebox.showwarning(
                    "Проверка данных", f"«{field['label']}»: {exc}",
                    parent=self)
                self.widgets[field["name"]].focus_set()
                return
        self.result = data
        self.destroy()


class TableWindow(tk.Toplevel):
    """Окно реестра: таблица, поиск, кнопки и выгрузка в Excel."""

    def __init__(self, app, spec: dict):
        super().__init__(app.root)
        self.app = app
        self.spec = spec
        self.section = spec["section"]
        self.rows = []
        self.title(spec["title"])
        self.geometry(spec.get("geometry", "1000x520"))
        self.minsize(700, 360)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_toolbar()
        self._build_table()
        self.refresh()

    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self)
        bar.grid(row=0, column=0, sticky="ew", **PAD)
        bar.columnconfigure(1, weight=1)
        ttk.Label(bar, text="Поиск:").grid(row=0, column=0)
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *_a: self._fill())
        ttk.Entry(bar, textvariable=self.search).grid(
            row=0, column=1, sticky="ew", padx=4)
        session = self.app.services.session
        col = 2
        buttons = []
        if session.can(self.section, "w") and self._fields():
            buttons += [("Добавить", self.add), ("Изменить", self.edit)]
        if session.can(self.section, "d"):
            buttons.append(("Удалить", self.delete))
        buttons += self.spec.get("extra_buttons", lambda _w: [])(self)
        if session.can(self.section, "x"):
            buttons.append(("В Excel", self.export))
        buttons.append(("Обновить", self.refresh))
        for text, command in buttons:
            ttk.Button(bar, text=text, command=command).grid(
                row=0, column=col, padx=2)
            col += 1

    def _build_table(self) -> None:
        frame = ttk.Frame(self)
        frame.grid(row=1, column=0, sticky="nsew", **PAD)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        keys = [c[0] for c in self.spec["columns"]]
        self.tree = ttk.Treeview(frame, columns=keys, show="headings",
                                 selectmode="browse")
        for key, label, width in self.spec["columns"]:
            self.tree.heading(key, text=label,
                              command=lambda k=key: self._sort(k))
            self.tree.column(key, width=width, stretch=True)
        scroll_y = ttk.Scrollbar(frame, orient="vertical",
                                 command=self.tree.yview)
        scroll_x = ttk.Scrollbar(frame, orient="horizontal",
                                 command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set,
                            xscrollcommand=scroll_x.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        for level, color in (("Высокий", "#F4B183"),
                             ("Средний", "#FFE699"),
                             ("Низкий", "#C6E0B4")):
            self.tree.tag_configure(level, background=color)
        if self.app.services.session.can(self.section, "w"):
            self.tree.bind("<Double-1>", lambda _e: self.edit())
        self.status = ttk.Label(self, anchor="w")
        self.status.grid(row=2, column=0, sticky="ew", **PAD)

    def refresh(self) -> None:
        """Загружает записи из базы данных заново."""
        try:
            loader = self.spec.get("loader")
            if loader:
                self.rows = loader(self.app)
            else:
                sql, params = self.spec["sql"], ()
                filt = self.spec.get("role_filter")
                if filt:
                    sql, params = filt(self.app, sql)
                self.rows = self.app.db.query(sql, params)
        except DatabaseError as exc:
            messagebox.showerror("Ошибка", str(exc), parent=self)
            self.rows = []
        self._fill()

    def _fill(self) -> None:
        """Отображает строки с учетом строки поиска."""
        self.tree.delete(*self.tree.get_children())
        needle = self.search.get().lower().strip()
        keys = [c[0] for c in self.spec["columns"]]
        shown = 0
        for row in self.rows:
            values = ["" if row.get(k) is None else row.get(k)
                      for k in keys]
            if needle and needle not in " ".join(map(str, values)).lower():
                continue
            tag = row.get("level") or row.get("tag") or ""
            self.tree.insert("", "end", iid=str(row["id"]), values=values,
                             tags=(tag,))
            shown += 1
        self.status.config(text=f"Показано записей: {shown} "
                                f"из {len(self.rows)}")

    def _sort(self, key: str) -> None:
        """Сортировка по щелчку на заголовке столбца."""
        reverse = getattr(self, "_sort_key", None) == key
        self.rows.sort(key=lambda r: (r.get(key) is None,
                                      str(r.get(key)).zfill(12)
                                      if isinstance(r.get(key), int)
                                      else str(r.get(key))),
                       reverse=reverse)
        self._sort_key = None if reverse else key
        self._fill()

    def selected_id(self):
        """Возвращает id выбранной строки или None."""
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Выбор записи", "Сначала выберите строку "
                                "в таблице", parent=self)
            return None
        return int(sel[0])

    def _fields(self) -> list:
        """Поля формы с учетом роли (у сотрудника форма короче)."""
        chooser = self.spec.get("fields_for")
        if chooser:
            return chooser(self.app)
        return self.spec.get("fields", [])

    def _record(self, record_id: int) -> dict:
        return self.app.db.query(
            f"SELECT * FROM {self.spec['table']} WHERE id = ?",
            (record_id,))[0]

    def add(self) -> None:
        defaults = self.spec.get("defaults", lambda _a: {})(self.app)
        dlg = EditDialog(self, self.app, "Новая запись: "
                         + self.spec["title"], self._fields(), defaults)
        self.wait_window(dlg)
        if dlg.result is None:
            return
        # Служебные поля (автор, статус) заполняются автоматически
        dlg.result.update(self.spec.get("insert_extra",
                                        lambda _a: {})(self.app))
        names = list(dlg.result)
        sql = (f"INSERT INTO {self.spec['table']} ({', '.join(names)}) "
               f"VALUES ({', '.join('?' * len(names))}) RETURNING id")
        self._save(sql, list(dlg.result.values()), "Добавление")

    def edit(self) -> None:
        record_id = self.selected_id()
        if record_id is None:
            return
        dlg = EditDialog(self, self.app, "Изменение записи №"
                         f"{record_id}", self._fields(),
                         self._record(record_id))
        self.wait_window(dlg)
        if dlg.result is None:
            return
        sets = ", ".join(f"{n} = ?" for n in dlg.result)
        sql = f"UPDATE {self.spec['table']} SET {sets} WHERE id = ?"
        self._save(sql, list(dlg.result.values()) + [record_id],
                   "Изменение")

    def _save(self, sql: str, params: list, action: str) -> None:
        try:
            self.app.db.execute(sql, params)
            self.app.services.log(action, self.spec["title"])
        except DatabaseError as exc:
            messagebox.showerror("Ошибка сохранения", str(exc),
                                 parent=self)
        self.refresh()
        self.app.update_dashboard()

    def delete(self) -> None:
        record_id = self.selected_id()
        if record_id is None:
            return
        if not messagebox.askyesno("Удаление", f"Удалить запись "
                                   f"№{record_id}?", parent=self):
            return
        self._save(f"DELETE FROM {self.spec['table']} WHERE id = ?",
                   [record_id], "Удаление")

    def export(self) -> None:
        from app.reports import export_table
        headers = [c[1] for c in self.spec["columns"]]
        keys = [c[0] for c in self.spec["columns"]]
        rows = [[r.get(k) for k in keys] for r in self.rows]
        path = export_table(self.spec["title"], headers, rows,
                            self.app.reports_dir())
        self.app.services.log("Выгрузка в Excel", self.spec["title"])
        messagebox.showinfo("Выгрузка", f"Файл сохранен:\n{path}",
                            parent=self)
