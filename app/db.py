"""Слой доступа к данным.

Модуль скрывает от остальной программы различия между PostgreSQL
(основная СУБД) и SQLite (резервный режим для демонстрации без сервера).
Во всех запросах приложения используется знак «?» для параметров,
при работе с PostgreSQL он заменяется на «%s».
"""
import datetime
import re
import sqlite3
from decimal import Decimal

from app.config import RESOURCE_DIR, DbConfig

SCHEMA_FILE = RESOURCE_DIR / "db" / "schema.sql"


class DatabaseError(Exception):
    """Ошибка работы с базой данных, понятная пользователю."""


def _normalize(value):
    """Приводит значения из PostgreSQL к простым типам Python."""
    if isinstance(value, datetime.datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, memoryview):
        return value.tobytes()
    return value


def _schema_for_sqlite(sql: str) -> str:
    """Переводит скрипт PostgreSQL в синтаксис SQLite."""
    sql = sql.replace("SERIAL PRIMARY KEY",
                      "INTEGER PRIMARY KEY AUTOINCREMENT")
    sql = sql.replace("BYTEA", "BLOB")
    sql = re.sub(r"NUMERIC\(\d+,\s*\d+\)", "REAL", sql)
    return sql


class Database:
    """Подключение к базе данных с единым интерфейсом запросов."""

    def __init__(self, config: DbConfig):
        self.config = config
        self.engine = config.engine
        self.conn = None

    def connect(self) -> None:
        """Открывает соединение с выбранной СУБД."""
        if self.engine == "postgres":
            try:
                import psycopg  # импорт здесь: модуль нужен только для PG
            except ImportError as exc:
                raise DatabaseError(
                    "Не установлен пакет psycopg для PostgreSQL") from exc
            try:
                self.conn = psycopg.connect(
                    host=self.config.host, port=self.config.port,
                    dbname=self.config.name, user=self.config.user,
                    password=self.config.password, connect_timeout=5)
            except psycopg.Error as exc:
                raise DatabaseError(
                    f"Нет связи с сервером PostgreSQL: {exc}") from exc
        else:
            self.config.sqlite_path.parent.mkdir(parents=True,
                                                 exist_ok=True)
            self.conn = sqlite3.connect(self.config.sqlite_path)
            # Включаем контроль внешних ключей, в SQLite он выключен
            self.conn.execute("PRAGMA foreign_keys = ON")

    def close(self) -> None:
        """Закрывает соединение."""
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    def _prepare(self, sql: str) -> str:
        """Подставляет нужный для СУБД знак параметра."""
        if self.engine == "postgres":
            return sql.replace("?", "%s")
        return sql
