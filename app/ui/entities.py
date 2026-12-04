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
