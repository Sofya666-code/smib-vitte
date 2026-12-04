"""Формирование отчетных документов в форматах .docx и .xlsx."""
import datetime
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.config import AUTHOR

# Цвета ячеек по уровню риска (заливка в Excel)
LEVEL_FILL = {
    "Низкий": "C6E0B4",
    "Средний": "FFE699",
    "Высокий": "F4B183",
}
THIN = Side(style="thin", color="808080")


def _stamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d-%H%M")


def _write_sheet(ws, headers: list, rows: list, widths: list) -> None:
    """Заполняет лист Excel таблицей с оформленной шапкой."""
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2F5597")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for row in rows:
        ws.append(row)
    for col, width in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(1, col).column_letter].width = width
    for line in ws.iter_rows(min_row=1, max_row=ws.max_row):
        for cell in line:
            cell.border = Border(left=THIN, right=THIN, top=THIN,
                                 bottom=THIN)
    ws.freeze_panes = "A2"


def export_risk_register(services, folder: Path) -> Path:
    """Реестр рисков ИБ в Excel с исходной и остаточной оценкой."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Реестр рисков"
    headers = ["№", "Актив", "Угроза (БДУ ФСТЭК)", "Уязвимость",
               "Вероятность", "Ущерб", "Риск", "Уровень", "Обработка",
               "Остаточный риск", "Остаточный уровень", "Владелец"]
    rows = []
    for r in services.risk_register():
        rows.append([r["id"], r["asset"], f'{r["threat_code"]} '
                     f'{r["threat"]}', r["vulnerability"] or "",
                     r["probability"], r["impact"], r["score"],
                     r["level"], r["treatment"], r["residual"],
                     r["residual_level"], r["owner"] or ""])
    _write_sheet(ws, headers, rows,
                 [5, 32, 45, 35, 12, 8, 8, 11, 12, 12, 14, 28])
    # Подсвечиваем уровни риска цветом
    for row in ws.iter_rows(min_row=2):
        for idx in (7, 10):
            fill = LEVEL_FILL.get(row[idx].value)
            if fill:
                row[idx].fill = PatternFill("solid", fgColor=fill)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"Реестр рисков {_stamp()}.xlsx"
    wb.save(path)
    return path


def export_table(title: str, headers: list, rows: list,
                 folder: Path) -> Path:
    """Выгрузка произвольной таблицы окна в Excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = title[:30]
    _write_sheet(ws, headers, rows, [max(10, len(h) + 4) for h in headers])
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{title} {_stamp()}.xlsx"
    wb.save(path)
    return path


def _base_document(title: str, org: str) -> Document:
    """Создает документ Word с шапкой организации."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    head = doc.add_paragraph(org)
    head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = caption.add_run(title.upper())
    run.bold = True
    run.font.size = Pt(14)
    doc.add_paragraph(
        "Дата формирования: "
        + datetime.date.today().strftime("%d.%m.%Y"))
    return doc


def _add_table(doc, headers: list, rows: list) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for cell, text in zip(table.rows[0].cells, headers):
        cell.text = text
        cell.paragraphs[0].runs[0].bold = True
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = "" if value is None else str(value)


def export_incident_report(services, date_from: str, date_to: str,
                           folder: Path) -> Path:
    """Отчет об инцидентах ИБ за период в Word."""
    org = services.setting("org_name")
    doc = _base_document("Отчет об инцидентах информационной "
                         "безопасности", org)
    doc.add_paragraph(f"Период: с {date_from} по {date_to}")
    rows = services.db.query(
        "SELECT i.id, i.detected_at, i.title, i.severity, i.status, "
        "a.name AS asset, i.resolution FROM incidents i "
        "LEFT JOIN assets a ON a.id = i.asset_id "
        "WHERE i.detected_at BETWEEN ? AND ? ORDER BY i.detected_at",
        (date_from, date_to))
    closed = sum(1 for r in rows if r["status"] == "Закрыт")
    doc.add_paragraph(f"Зарегистрировано инцидентов: {len(rows)}, "
                      f"из них закрыто: {closed}.")
    _add_table(doc, ["№", "Дата", "Инцидент", "Тяжесть", "Статус",
                     "Актив", "Принятые меры"],
               [[r["id"], r["detected_at"], r["title"], r["severity"],
                 r["status"], r["asset"], r["resolution"] or "-"]
                for r in rows])
    doc.add_paragraph()
    doc.add_paragraph("Ответственный: "
                      + services.session.user["full_name"])
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"Отчет об инцидентах {_stamp()}.docx"
    doc.save(path)
    services.log("Отчет", f"Инциденты {date_from} - {date_to}")
    return path


def export_smib_summary(services, folder: Path) -> Path:
    """Сводный отчет о состоянии СМИБ в Word."""
    org = services.setting("org_name")
    doc = _base_document("Сводный отчет о состоянии системы менеджмента "
                         "информационной безопасности", org)
    stats = services.dashboard()
    doc.add_paragraph(
        f"Учтено информационных активов: {stats['assets']}. "
        f"Рисков в реестре: {stats['risks']}, из них высоких: "
        f"{stats['high']}. Открытых инцидентов: "
        f"{stats['open_incidents']}. Внедренных мер защиты: "
        f"{stats['controls']}. Запланированных аудитов: "
        f"{stats['audits']}.")
    doc.add_paragraph("Реестр рисков").runs[0].bold = True
    _add_table(doc, ["№", "Актив", "Угроза", "Риск", "Уровень",
                     "Остаточный", "Обработка"],
               [[r["id"], r["asset"], r["threat_code"], r["score"],
                 r["level"], r["residual"], r["treatment"]]
                for r in services.risk_register()])
    doc.add_paragraph()
    doc.add_paragraph("План аудитов").runs[0].bold = True
    audits = services.db.query("SELECT title, planned_date, status "
                               "FROM audits ORDER BY planned_date")
    _add_table(doc, ["Аудит", "Дата", "Статус"],
               [[a["title"], a["planned_date"], a["status"]]
                for a in audits])
    doc.add_paragraph()
    doc.add_paragraph(f"Сформировано в АИС «СМИБ-Витте». "
                      f"Разработчик: {AUTHOR}.")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"Сводный отчет СМИБ {_stamp()}.docx"
    doc.save(path)
    services.log("Отчет", "Сводный отчет СМИБ")
    return path
