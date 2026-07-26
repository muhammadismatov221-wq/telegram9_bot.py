"""
utils/excel_export.py
Экспорти ҳисоботҳо ба файли Excel (.xlsx) бо истифода аз openpyxl.
"""

import os
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from config import EXPORT_DIR
from models import DailyReport


HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF")


def export_reports_to_excel(reports: list[DailyReport], filename_prefix: str = "hisobot") -> str:
    """
    Сохтани файли Excel аз рӯйхати DailyReport-ҳо.
    Бармегардонад: роҳи (path) файли эҷодшуда.
    """
    os.makedirs(EXPORT_DIR, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Ҳисобот"

    headers = [
        "Сана",
        "Боқимондаи дирӯз",
        "Пухта шуд",
        "Ҳамагӣ",
        "Фурӯхта шуд",
        "Боқӣ монд",
    ]
    ws.append(headers)

    for col_idx, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")

    for report in reports:
        ws.append([
            report.report_date.strftime("%d.%m.%Y"),
            report.yesterday_remaining,
            report.today_cooked,
            report.total,
            report.sold,
            report.remaining,
        ])

    # Танзими паҳнои сутунҳо
    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 20

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(EXPORT_DIR, f"{filename_prefix}_{timestamp}.xlsx")
    wb.save(filepath)
    return filepath
