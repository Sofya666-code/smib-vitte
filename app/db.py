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
