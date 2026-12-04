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

    # ----- журнал -----
    def log(self, action: str, details: str = "") -> None:
        """Записывает действие пользователя в журнал аудита."""
        user_id = self.session.user_id if self.session else None
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        self.db.execute("INSERT INTO action_log (user_id, action, details, "
                        "created_at) VALUES (?, ?, ?, ?)",
                        (user_id, action, details, stamp))

    # ----- вход -----
    def login(self, login: str, password: str) -> Session:
        """Проверяет логин и пароль, блокирует после серии ошибок."""
        rows = self.db.query(
            "SELECT u.*, r.code AS role_code FROM users u "
            "JOIN roles r ON r.id = u.role_id WHERE u.login = ?",
            (login.strip(),))
        if not rows:
            raise AuthError("Неверный логин или пароль")
        user = rows[0]
        if not user["is_active"]:
            raise AuthError("Учетная запись заблокирована. "
                            "Обратитесь к администратору")
        if not check_password(password, user["password_hash"]):
            attempts = user["failed_attempts"] + 1
            limit = self.setting_int("max_attempts", 5)
            active = 0 if attempts >= limit else 1
            self.db.execute("UPDATE users SET failed_attempts = ?, "
                            "is_active = ? WHERE id = ?",
                            (attempts, active, user["id"]))
            self.db.execute(
                "INSERT INTO action_log (user_id, action, details, "
                "created_at) VALUES (?, ?, ?, ?)",
                (user["id"], "Неудачный вход", f"Попытка {attempts}",
                 datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
            if not active:
                raise AuthError("Превышено число попыток. "
                                "Учетная запись заблокирована")
            raise AuthError("Неверный логин или пароль")
        self.db.execute("UPDATE users SET failed_attempts = 0 "
                        "WHERE id = ?", (user["id"],))
        self.session = Session(user)
        self.log("Вход в систему", user["login"])
        return self.session

    def change_password(self, old: str, new: str) -> None:
        """Смена пароля текущим пользователем."""
        stored = self.db.scalar("SELECT password_hash FROM users "
                                "WHERE id = ?", (self.session.user_id,))
        if not check_password(old, stored):
            raise AuthError("Текущий пароль введен неверно")
        self.db.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                        (hash_password(new), self.session.user_id))
        self.log("Смена пароля")

    # ----- риски -----
    def risk_level(self, score: int) -> str:
        """Определяет уровень риска по шкале из настроек."""
        low = self.setting_int("low_max", 6)
        medium = self.setting_int("medium_max", 12)
        if score <= low:
            return LEVEL_LOW
        if score <= medium:
            return LEVEL_MEDIUM
        return LEVEL_HIGH

    def risk_register(self) -> list:
        """Реестр рисков с исходной и остаточной оценкой."""
        rows = self.db.query(
            "SELECT r.id, a.name AS asset, t.code AS threat_code, "
            "t.name AS threat, v.name AS vulnerability, r.probability, "
            "r.impact, r.treatment, r.status, u.full_name AS owner, "
            "r.review_date, "
            "(SELECT MIN(rc.residual_probability * rc.residual_impact) "
            " FROM risk_controls rc WHERE rc.risk_id = r.id) AS residual "
            "FROM risks r JOIN assets a ON a.id = r.asset_id "
            "JOIN threats t ON t.id = r.threat_id "
            "LEFT JOIN vulnerabilities v ON v.id = r.vulnerability_id "
            "LEFT JOIN users u ON u.id = r.owner_id ORDER BY r.id")
        for row in rows:
            row["score"] = row["probability"] * row["impact"]
            row["level"] = self.risk_level(row["score"])
            if row["residual"] is None:
                row["residual"] = row["score"]
            row["residual_level"] = self.risk_level(row["residual"])
        return rows

    def dashboard(self) -> dict:
        """Сводные показатели для главного окна."""
        risks = self.risk_register()
        high = sum(1 for r in risks if r["level"] == LEVEL_HIGH)
        q = self.db.scalar
        if self.session and self.session.role == "employee":
            # Сотрудник видит только свои обращения
            own = q("SELECT COUNT(*) FROM incidents WHERE status <> "
                    "'Закрыт' AND reported_by = ?", (self.session.user_id,))
            return {"open_incidents": own}
        return {
            "assets": q("SELECT COUNT(*) FROM assets"),
            "risks": len(risks),
            "high": high,
            "open_incidents": q("SELECT COUNT(*) FROM incidents "
                                "WHERE status <> 'Закрыт'"),
            "controls": q("SELECT COUNT(*) FROM controls "
                          "WHERE status = 'Внедрена'"),
            "audits": q("SELECT COUNT(*) FROM audits "
                        "WHERE status = 'Запланирован'"),
        }
