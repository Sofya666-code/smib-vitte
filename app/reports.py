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
