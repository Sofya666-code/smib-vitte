"""Бизнес-логика: оценка рисков, журнал действий, вход в систему."""
import datetime

from app.security import Session, check_password, hash_password

LEVEL_LOW = "Низкий"
LEVEL_MEDIUM = "Средний"
LEVEL_HIGH = "Высокий"


class AuthError(Exception):
    """Ошибка входа в систему."""


class Services:
    """Набор операций приложения поверх базы данных."""

    def __init__(self, db):
        self.db = db
        self.session = None

    # ----- настройки -----
    def setting(self, key: str, default: str = "") -> str:
        """Возвращает значение настройки из таблицы settings."""
        value = self.db.scalar("SELECT value FROM settings WHERE key = ?",
                               (key,))
        return default if value is None else str(value)

    def setting_int(self, key: str, default: int) -> int:
        try:
            return int(self.setting(key, str(default)))
        except ValueError:
            return default

    def save_setting(self, key: str, value: str) -> None:
        self.db.execute("UPDATE settings SET value = ? WHERE key = ?",
                        (value, key))
        self.log("Изменение настроек", f"{key} = {value}")
