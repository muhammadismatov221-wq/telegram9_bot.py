"""
utils/formatting.py
Функсияҳои ёридиҳанда барои сохтани матни ҳисоботҳо, ки ба админ ва
корманд фиристода мешаванд.
"""

from models import DailyReport, User


def format_start_day_report(report: DailyReport) -> str:
    """Ҳисобот баъд аз 'Оғози рӯз', ки ба админ фиристода мешавад."""
    return (
        "━━━━━━━━━━━━━━\n"
        "📅 Оғози рӯз\n"
        "━━━━━━━━━━━━━━\n\n"
        f"Боқимондаи дирӯз: {report.yesterday_remaining}\n\n"
        f"Имрӯз пухта шуд: {report.today_cooked}\n\n"
        f"Ҳамагӣ:\n{report.total}"
    )


def format_start_day_employee(report: DailyReport) -> str:
    """Ҷавоб ба корманд баъд аз ворид кардани миқдори пухташуда."""
    return f"Имрӯз барои фурӯш:\n\n{report.total} дона"


def format_sale_employee(sold_now: int, remaining_stock: int) -> str:
    """Ҷавоб ба корманд баъд аз фурӯш."""
    return f"Фурӯхта шуд:\n{sold_now}\n\nБоқӣ:\n{remaining_stock}"


def format_sale_admin(sold_now: int, remaining_stock: int, employee: User) -> str:
    """Ҳисобот ба админ баъд аз ҳар фурӯш."""
    return (
        "━━━━━━━━━━━━━━\n"
        "🛒 Фурӯш\n"
        "━━━━━━━━━━━━━━\n\n"
        f"Корманд: {employee.fullname}\n\n"
        f"Фурӯхта шуд:\n{sold_now}\n\n"
        f"Боқӣ:\n{remaining_stock}"
    )


def format_end_day_admin(report: DailyReport) -> str:
    """Ҳисоботи ниҳоии рӯз, ки ба админ фиристода мешавад."""
    return (
        "━━━━━━━━━━━━━━\n"
        "🌙 Ҳисоботи рӯз\n"
        "━━━━━━━━━━━━━━\n\n"
        f"Боқӣ:\n{report.remaining}\n\n"
        f"Фурӯхта шуд:\n{report.sold}\n\n"
        f"Пухта шуд:\n{report.today_cooked}"
    )


def format_daily_report_admin(report: DailyReport | None, title: str) -> str:
    """Ҳисоботи умумӣ барои дугмаҳои 'Имрӯз' / 'Дирӯз' дар менюи админ."""
    if report is None:
        return f"{title}\n\nБарои ин сана ҳанӯз ҳисобот вуҷуд надорад."
    return (
        f"{title} ({report.report_date.strftime('%d.%m.%Y')})\n\n"
        f"Боқимондаи дирӯз: {report.yesterday_remaining}\n"
        f"Пухта шуд: {report.today_cooked}\n"
        f"Ҳамагӣ барои фурӯш: {report.total}\n"
        f"Фурӯхта шуд: {report.sold}\n"
        f"Ҳозира дар анбор: {report.current_stock()}\n"
        f"Боқӣ (дар анҷоми рӯз): {report.remaining if report.is_closed else 'рӯз ҳанӯз тамом нашудааст'}"
    )


def format_month_summary(year: int, month: int, summary: dict) -> str:
    """Ҳисоботи ҷамъбастии моҳ."""
    return (
        f"📆 Ҳисоботи моҳ ({month:02d}.{year})\n\n"
        f"Рӯзҳои сабтшуда: {summary['days']}\n"
        f"Ҷамъи пухта шуда: {summary['total_cooked']}\n"
        f"Ҷамъи фурӯхта шуда: {summary['total_sold']}\n"
        f"Боқимонда (охирин рӯз): {summary['last_remaining']}"
    )
