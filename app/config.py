"""Настройки подключения и общие константы приложения «СМИБ-Витте».

Параметры читаются из файла .env в корне проекта. Если файла нет,
используются значения по умолчанию: локальная база SQLite из папки db.
"""
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Корневой каталог проекта (папка, в которой лежит main.py).
# В собранном .exe данные хранятся рядом с исполняемым файлом,
# а скрипт структуры базы - во временной папке PyInstaller.
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    RESOURCE_DIR = BASE_DIR

# Загружаем переменные окружения из .env, если файл существует
load_dotenv(BASE_DIR / ".env")

APP_NAME = "СМИБ-Витте"
APP_TITLE = "АИС учета рисков и инцидентов информационной безопасности"
APP_VERSION = "1.0.0"
AUTHOR = "Блинова Софья Викторовна"
ORGANIZATION = "ЧОУ ВО «Московский университет им. С.Ю. Витте»"


@dataclass
class DbConfig:
    """Параметры подключения к базе данных."""

    engine: str
    host: str
    port: int
    name: str
    user: str
    password: str
    sqlite_path: Path


def load_db_config() -> DbConfig:
    """Считывает параметры базы данных из переменных окружения."""
    return DbConfig(
        engine=os.getenv("DB_ENGINE", "sqlite").lower(),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        name=os.getenv("DB_NAME", "smib_vitte"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        sqlite_path=BASE_DIR / os.getenv("SQLITE_PATH", "db/smib_vitte.db"),
    )


# Папка для сформированных отчетов по умолчанию
REPORTS_DIR = BASE_DIR / "reports"
