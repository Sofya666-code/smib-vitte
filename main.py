"""Точка входа АИС «СМИБ-Витте».

Запуск:  python main.py
Пересоздать тестовую базу SQLite:  python main.py --reset-db
"""
import sys
import tkinter as tk
from tkinter import messagebox

from app.config import load_db_config
from app.db import Database, DatabaseError
from app.seed_data import seed
from app.services import Services
from app.ui.main_window import App


def prepare_database() -> Database:
    """Подключается к базе, создает таблицы и тестовые данные."""
    config = load_db_config()
    if "--reset-db" in sys.argv and config.engine != "postgres":
        config.sqlite_path.unlink(missing_ok=True)
    db = Database(config)
    db.connect()
    db.init_schema()
    if db.is_empty():
        seed(db)
    return db
