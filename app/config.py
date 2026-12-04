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
