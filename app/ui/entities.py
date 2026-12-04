"""Описание реестров: столбцы таблиц, поля форм и запросы."""
import datetime

FK_ASSETS = "SELECT id, name AS title FROM assets ORDER BY name"
FK_USERS = "SELECT id, full_name AS title FROM users ORDER BY full_name"
FK_CATEGORIES = ("SELECT id, name AS title FROM asset_categories "
                 "ORDER BY name")
FK_DEPARTMENTS = "SELECT id, name AS title FROM departments ORDER BY name"
FK_THREATS = ("SELECT id, code || ' ' || name AS title FROM threats "
              "ORDER BY code")
FK_VULNS = "SELECT id, name AS title FROM vulnerabilities ORDER BY name"
FK_CONTROLS = ("SELECT id, code || ' ' || name AS title FROM controls "
               "ORDER BY code")
FK_AUDITS = "SELECT id, title FROM audits ORDER BY planned_date"

SCALE_3 = {"kind": "int", "min": 1, "max": 3, "required": True}
SCALE_5 = {"kind": "int", "min": 1, "max": 5, "required": True}


def _today(_app) -> dict:
    return {"detected_at": datetime.date.today().isoformat()}


ASSETS = {
    "title": "Реестр информационных активов",
    "section": "assets",
    "table": "assets",
    "sql": ("SELECT a.id, a.name, c.name AS category, d.name AS dept, "
            "u.full_name AS owner, a.confidentiality, a.integrity, "
            "a.availability, a.location FROM assets a "
            "JOIN asset_categories c ON c.id = a.category_id "
            "LEFT JOIN departments d ON d.id = a.department_id "
            "LEFT JOIN users u ON u.id = a.owner_id ORDER BY a.id"),
    "columns": [("id", "№", 40), ("name", "Актив", 230),
                ("category", "Категория", 150),
                ("dept", "Подразделение", 190),
                ("owner", "Владелец", 170), ("confidentiality", "К", 40),
                ("integrity", "Ц", 40), ("availability", "Д", 40),
                ("location", "Размещение", 150)],
    "fields": [
        {"name": "name", "label": "Наименование", "kind": "text",
         "required": True},
        {"name": "category_id", "label": "Категория", "kind": "fk",
         "sql": FK_CATEGORIES, "required": True},
        {"name": "department_id", "label": "Подразделение", "kind": "fk",
         "sql": FK_DEPARTMENTS},
        {"name": "owner_id", "label": "Владелец", "kind": "fk",
         "sql": FK_USERS},
        dict(SCALE_3, name="confidentiality",
             label="Конфиденциальность (1-3)"),
        dict(SCALE_3, name="integrity", label="Целостность (1-3)"),
        dict(SCALE_3, name="availability", label="Доступность (1-3)"),
        {"name": "location", "label": "Размещение", "kind": "text"},
        {"name": "description", "label": "Описание", "kind": "memo"},
    ],
}

THREATS = {
    "title": "Угрозы (БДУ ФСТЭК России)",
    "section": "threats",
    "table": "threats",
    "sql": "SELECT id, code, name, source FROM threats ORDER BY code",
    "columns": [("id", "№", 40), ("code", "Код", 80),
                ("name", "Наименование угрозы", 520),
                ("source", "Источник", 170)],
    "fields": [
        {"name": "code", "label": "Код УБИ", "kind": "text",
         "required": True},
        {"name": "name", "label": "Наименование", "kind": "text",
         "required": True},
        {"name": "source", "label": "Источник угрозы", "kind": "choice",
         "options": ["Внешний нарушитель", "Внутренний нарушитель",
                     "Техногенный", "Природный"], "required": True},
        {"name": "description", "label": "Описание", "kind": "memo"},
    ],
}

VULNERABILITIES = {
    "title": "Уязвимости",
    "section": "vulnerabilities",
    "table": "vulnerabilities",
    "sql": ("SELECT v.id, v.name, c.name AS category, v.severity "
            "FROM vulnerabilities v LEFT JOIN asset_categories c "
            "ON c.id = v.category_id ORDER BY v.id"),
    "columns": [("id", "№", 40), ("name", "Уязвимость", 460),
                ("category", "Категория активов", 200),
                ("severity", "Критичность", 90)],
    "fields": [
        {"name": "name", "label": "Наименование", "kind": "text",
         "required": True},
        {"name": "category_id", "label": "Категория активов",
         "kind": "fk", "sql": FK_CATEGORIES},
        dict(SCALE_3, name="severity", label="Критичность (1-3)"),
        {"name": "description", "label": "Описание", "kind": "memo"},
    ],
}


def _risk_loader(app) -> list:
    return app.services.risk_register()


RISKS = {
    "title": "Реестр рисков информационной безопасности",
    "section": "risks",
    "table": "risks",
    "geometry": "1180x540",
    "loader": _risk_loader,
    "columns": [("id", "№", 40), ("asset", "Актив", 210),
                ("threat_code", "Угроза", 70),
                ("vulnerability", "Уязвимость", 230),
                ("probability", "В", 35), ("impact", "У", 35),
                ("score", "Риск", 45), ("level", "Уровень", 75),
                ("treatment", "Обработка", 85),
                ("residual", "Остат.", 50), ("status", "Статус", 95),
                ("review_date", "Пересмотр", 85)],
    "fields": [
        {"name": "asset_id", "label": "Актив", "kind": "fk",
         "sql": FK_ASSETS, "required": True},
        {"name": "threat_id", "label": "Угроза", "kind": "fk",
         "sql": FK_THREATS, "required": True},
        {"name": "vulnerability_id", "label": "Уязвимость", "kind": "fk",
         "sql": FK_VULNS},
        dict(SCALE_5, name="probability", label="Вероятность (1-5)"),
        dict(SCALE_5, name="impact", label="Ущерб (1-5)"),
        {"name": "treatment", "label": "Способ обработки",
         "kind": "choice", "required": True,
         "options": ["Снижение", "Принятие", "Избежание", "Передача"]},
        {"name": "status", "label": "Статус", "kind": "choice",
         "required": True,
         "options": ["Выявлен", "В обработке", "Принят", "Закрыт"]},
        {"name": "owner_id", "label": "Владелец риска", "kind": "fk",
         "sql": FK_USERS},
        {"name": "review_date", "label": "Дата пересмотра",
         "kind": "date"},
    ],
}

CONTROLS = {
    "title": "Меры защиты (ГОСТ Р ИСО/МЭК 27002-2021)",
    "section": "controls",
    "table": "controls",
    "sql": ("SELECT id, code, name, control_type, cost, status "
            "FROM controls ORDER BY id"),
    "columns": [("id", "№", 40), ("code", "Пункт", 60),
                ("name", "Мера защиты", 420),
                ("control_type", "Тип", 130), ("cost", "Стоимость, руб.",
                                               110),
                ("status", "Статус", 110)],
    "fields": [
        {"name": "code", "label": "Пункт стандарта", "kind": "text",
         "required": True},
        {"name": "name", "label": "Наименование меры", "kind": "text",
         "required": True},
        {"name": "control_type", "label": "Тип меры", "kind": "choice",
         "required": True, "options": ["Организационная", "Техническая",
                                       "Физическая", "Правовая"]},
        {"name": "cost", "label": "Стоимость, руб.", "kind": "money",
         "required": True},
        {"name": "status", "label": "Статус", "kind": "choice",
         "required": True,
         "options": ["Планируется", "Внедряется", "Внедрена"]},
    ],
}

INCIDENT_FIELDS_FULL = [
    {"name": "title", "label": "Краткое описание", "kind": "text",
     "required": True},
    {"name": "description", "label": "Подробности", "kind": "memo"},
    {"name": "asset_id", "label": "Затронутый актив", "kind": "fk",
     "sql": FK_ASSETS},
    {"name": "detected_at", "label": "Дата обнаружения", "kind": "date",
     "required": True},
    {"name": "severity", "label": "Тяжесть", "kind": "choice",
     "required": True, "options": ["Низкая", "Средняя", "Высокая"]},
    {"name": "status", "label": "Статус", "kind": "choice",
     "required": True,
     "options": ["Новый", "В работе", "Расследование", "Закрыт"]},
    {"name": "resolved_at", "label": "Дата закрытия", "kind": "date"},
    {"name": "resolution", "label": "Принятые меры", "kind": "memo"},
]

INCIDENT_FIELDS_EMPLOYEE = INCIDENT_FIELDS_FULL[:5]


def _incident_fields(app) -> list:
    if app.services.session.role == "employee":
        return INCIDENT_FIELDS_EMPLOYEE
    return INCIDENT_FIELDS_FULL


def _incident_extra(app) -> dict:
    extra = {"reported_by": app.services.session.user_id}
    if app.services.session.role == "employee":
        extra["status"] = "Новый"
    return extra


def _incident_filter(app, sql: str):
    """Сотрудник видит только инциденты, о которых сообщил сам."""
    if app.services.session.role == "employee":
        sql = sql.replace("ORDER BY", "WHERE i.reported_by = ? ORDER BY")
        return sql, (app.services.session.user_id,)
    return sql, ()


INCIDENTS = {
    "title": "Журнал инцидентов информационной безопасности",
    "section": "incidents",
    "table": "incidents",
    "geometry": "1100x520",
    "sql": ("SELECT i.id, i.detected_at, i.title, a.name AS asset, "
            "i.severity, i.status, u.full_name AS author, "
            "(SELECT COUNT(*) FROM attachments f WHERE f.incident_id = "
            "i.id) AS files FROM incidents i "
            "LEFT JOIN assets a ON a.id = i.asset_id "
            "LEFT JOIN users u ON u.id = i.reported_by "
            "ORDER BY i.detected_at DESC"),
    "role_filter": _incident_filter,
    "columns": [("id", "№", 40), ("detected_at", "Дата", 85),
                ("title", "Инцидент", 300), ("asset", "Актив", 200),
                ("severity", "Тяжесть", 75), ("status", "Статус", 100),
                ("author", "Сообщил", 190), ("files", "Файлы", 50)],
    "fields_for": _incident_fields,
    "insert_extra": _incident_extra,
    "defaults": _today,
}

AUDITS = {
    "title": "План внутренних аудитов ИБ",
    "section": "audits",
    "table": "audits",
    "sql": ("SELECT a.id, a.planned_date, a.title, u.full_name AS "
            "auditor, a.status, a.result FROM audits a "
            "LEFT JOIN users u ON u.id = a.auditor_id "
            "ORDER BY a.planned_date"),
    "columns": [("id", "№", 40), ("planned_date", "Дата", 85),
                ("title", "Аудит", 340), ("auditor", "Аудитор", 190),
                ("status", "Статус", 110), ("result", "Результат", 220)],
    "fields": [
        {"name": "title", "label": "Наименование аудита", "kind": "text",
         "required": True},
        {"name": "planned_date", "label": "Плановая дата", "kind": "date",
         "required": True},
        {"name": "auditor_id", "label": "Аудитор", "kind": "fk",
         "sql": FK_USERS},
        {"name": "scope", "label": "Область аудита", "kind": "memo"},
        {"name": "status", "label": "Статус", "kind": "choice",
         "required": True,
         "options": ["Запланирован", "Проводится", "Проведен"]},
        {"name": "result", "label": "Результат", "kind": "memo"},
    ],
}

FINDINGS = {
    "title": "Несоответствия по результатам аудитов",
    "section": "audits",
    "table": "audit_findings",
    "sql": ("SELECT f.id, a.title AS audit, f.finding, c.code AS ctrl, "
            "f.deadline, f.status FROM audit_findings f "
            "JOIN audits a ON a.id = f.audit_id "
            "LEFT JOIN controls c ON c.id = f.control_id ORDER BY f.id"),
    "columns": [("id", "№", 40), ("audit", "Аудит", 260),
                ("finding", "Несоответствие", 380),
                ("ctrl", "Мера", 60), ("deadline", "Срок", 85),
                ("status", "Статус", 90)],
    "fields": [
        {"name": "audit_id", "label": "Аудит", "kind": "fk",
         "sql": FK_AUDITS, "required": True},
        {"name": "finding", "label": "Несоответствие", "kind": "memo",
         "required": True},
        {"name": "control_id", "label": "Корректирующая мера",
         "kind": "fk", "sql": FK_CONTROLS},
        {"name": "deadline", "label": "Срок устранения", "kind": "date"},
        {"name": "status", "label": "Статус", "kind": "choice",
         "required": True, "options": ["Открыто", "Устранено"]},
    ],
}

DEPARTMENTS = {
    "title": "Подразделения университета",
    "section": "departments",
    "table": "departments",
    "sql": "SELECT id, name, head, phone, location FROM departments "
           "ORDER BY name",
    "columns": [("id", "№", 40), ("name", "Подразделение", 300),
                ("head", "Руководитель", 160), ("phone", "Телефон", 80),
                ("location", "Адрес", 260)],
    "fields": [
        {"name": "name", "label": "Наименование", "kind": "text",
         "required": True},
        {"name": "head", "label": "Руководитель", "kind": "text"},
        {"name": "phone", "label": "Внутренний телефон", "kind": "text"},
        {"name": "location", "label": "Адрес", "kind": "text"},
    ],
}

LOG = {
    "title": "Журнал действий пользователей",
    "section": "log",
    "table": "action_log",
    "sql": ("SELECT l.id, l.created_at, u.login, l.action, l.details "
            "FROM action_log l LEFT JOIN users u ON u.id = l.user_id "
            "ORDER BY l.id DESC"),
    "columns": [("id", "№", 50), ("created_at", "Время", 130),
                ("login", "Пользователь", 110), ("action", "Действие",
                                                 170),
                ("details", "Подробности", 400)],
}
