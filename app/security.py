"""Аутентификация, хранение паролей и разграничение прав доступа."""
import hashlib
import hmac
import secrets

# Число итераций PBKDF2: замедляет подбор пароля по украденному хешу
ITERATIONS = 200_000

# Матрица доступа: роль -> раздел -> набор разрешенных действий.
# r - просмотр, w - добавление и изменение, d - удаление, x - экспорт
ACCESS_MATRIX = {
    "admin": {
        "assets": "rwdx", "threats": "rwdx", "vulnerabilities": "rwdx",
        "risks": "rwdx", "controls": "rwdx", "incidents": "rwdx",
        "audits": "rwdx", "users": "rwdx", "departments": "rwdx",
        "log": "rx", "settings": "rw", "reports": "rx",
    },
    "security": {
        "assets": "rwx", "threats": "rwx", "vulnerabilities": "rwx",
        "risks": "rwdx", "controls": "rwx", "incidents": "rwdx",
        "audits": "rwdx", "departments": "r", "reports": "rx",
    },
    "employee": {
        "incidents": "rw", "assets": "r",
    },
}

ROLE_NAMES = {
    "admin": "Администратор",
    "security": "Специалист по ИБ",
    "employee": "Сотрудник",
}


def hash_password(password: str) -> str:
    """Возвращает строку «соль$хеш» для хранения в базе."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 bytes.fromhex(salt), ITERATIONS)
    return f"{salt}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    """Сравнивает введенный пароль с сохраненным хешем."""
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    test = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                               bytes.fromhex(salt), ITERATIONS)
    # compare_digest защищает от атаки по времени сравнения
    return hmac.compare_digest(test.hex(), digest)


def password_problems(password: str, min_length: int = 8) -> list:
    """Проверяет пароль на соответствие парольной политике."""
    problems = []
    if len(password) < min_length:
        problems.append(f"длина не менее {min_length} символов")
    if not any(ch.isdigit() for ch in password):
        problems.append("хотя бы одна цифра")
    if not any(ch.isalpha() for ch in password):
        problems.append("хотя бы одна буква")
    if password.lower() == password or password.upper() == password:
        problems.append("строчные и прописные буквы")
    return problems


class Session:
    """Сведения о вошедшем пользователе и проверка его прав."""

    def __init__(self, user: dict):
        self.user = user
        self.role = user["role_code"]

    @property
    def user_id(self) -> int:
        return self.user["id"]

    @property
    def role_name(self) -> str:
        return ROLE_NAMES.get(self.role, self.role)

    def can(self, section: str, action: str = "r") -> bool:
        """Разрешено ли действие action в разделе section."""
        return action in ACCESS_MATRIX.get(self.role, {}).get(section, "")
