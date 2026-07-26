"""
database.py
Пайвастшавӣ ба SQLite тавассути SQLAlchemy (async) ва тамоми функсияҳои
кор бо база (CRUD): корбарон, ҳисоботи ҳаррӯза, фурӯшот.
"""

import logging
from datetime import date, datetime, timedelta
from calendar import monthrange
from typing import Optional, Sequence

from sqlalchemy import select, func, extract
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import DB_PATH
from models import Base, User, RoleEnum, DailyReport, Sale

logger = logging.getLogger(__name__)

# Эҷоди феҳристи 'data', агар вуҷуд надошта бошад
import os
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    """Эҷоди ҳамаи ҷадвалҳо дар база (агар вуҷуд надошта бошанд)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Базаи маълумот омода шуд.")


# =========================================================
#  USERS
# =========================================================

async def get_user_by_telegram_id(telegram_id: int) -> Optional[User]:
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()


async def create_user(telegram_id: int, fullname: str, role: RoleEnum) -> User:
    async with async_session() as session:
        user = User(telegram_id=telegram_id, fullname=fullname, role=role)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        logger.info(f"Корбари нав сабт шуд: {user}")
        return user


async def deactivate_user(telegram_id: int) -> bool:
    """Ғайрифаъол кардани корманд (ба ҷои нест кардани комил барои нигоҳ доштани таърих)."""
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return False
        user.is_active = False
        await session.commit()
        logger.info(f"Корманд ғайрифаъол шуд: {user}")
        return True


async def get_all_employees(active_only: bool = True) -> Sequence[User]:
    async with async_session() as session:
        query = select(User).where(User.role == RoleEnum.EMPLOYEE)
        if active_only:
            query = query.where(User.is_active == True)  # noqa: E712
        result = await session.execute(query)
        return result.scalars().all()


async def get_all_admins(active_only: bool = True) -> Sequence[User]:
    async with async_session() as session:
        query = select(User).where(User.role == RoleEnum.ADMIN)
        if active_only:
            query = query.where(User.is_active == True)  # noqa: E712
        result = await session.execute(query)
        return result.scalars().all()


async def is_admin(telegram_id: int) -> bool:
    user = await get_user_by_telegram_id(telegram_id)
    return bool(user and user.role == RoleEnum.ADMIN and user.is_active)


# =========================================================
#  DAILY REPORTS
# =========================================================

async def get_report_by_date(report_date: date) -> Optional[DailyReport]:
    async with async_session() as session:
        result = await session.execute(
            select(DailyReport).where(DailyReport.report_date == report_date)
        )
        return result.scalar_one_or_none()


async def get_last_report_before(report_date: date) -> Optional[DailyReport]:
    """Гирифтани охирин ҳисоботи пеш аз санаи додашуда (барои ёфтани боқимондаи дирӯз)."""
    async with async_session() as session:
        result = await session.execute(
            select(DailyReport)
            .where(DailyReport.report_date < report_date)
            .order_by(DailyReport.report_date.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()


async def start_day(cooked_today: int) -> DailyReport:
    """
    Оғози рӯз: агар ҳисоботи имрӯза вуҷуд надошта бошад, онро эҷод мекунад.
    Агар вуҷуд дошта бошад (масалан, дубора пухта шуда бошад), today_cooked-ро зам мекунад.
    """
    today = date.today()
    async with async_session() as session:
        result = await session.execute(
            select(DailyReport).where(DailyReport.report_date == today)
        )
        report = result.scalar_one_or_none()

        if report is None:
            # Ёфтани боқимондаи дирӯз аз охирин сабти пешина
            prev_result = await session.execute(
                select(DailyReport)
                .where(DailyReport.report_date < today)
                .order_by(DailyReport.report_date.desc())
                .limit(1)
            )
            prev_report = prev_result.scalar_one_or_none()
            yesterday_remaining = prev_report.remaining if prev_report else 0

            report = DailyReport(
                report_date=today,
                yesterday_remaining=yesterday_remaining,
                today_cooked=cooked_today,
                total=yesterday_remaining + cooked_today,
                sold=0,
                remaining=0,
            )
            session.add(report)
        else:
            # Агар аллакай ҳисоботи имрӯза вуҷуд дошта бошад -> илова кардан ба пухта шуда
            report.today_cooked += cooked_today
            report.total = report.yesterday_remaining + report.today_cooked

        await session.commit()
        await session.refresh(report)
        logger.info(f"Оғози рӯз сабт шуд: {report}")
        return report


async def register_sale(employee_id: int, quantity: int) -> tuple[DailyReport, Sale]:
    """
    Сабт кардани як амали фурӯш.
    - Ба ҷадвали Sales як сабти нав илова мекунад
    - Дар DailyReport майдони sold-ро зиёд мекунад
    """
    today = date.today()
    async with async_session() as session:
        result = await session.execute(
            select(DailyReport).where(DailyReport.report_date == today)
        )
        report = result.scalar_one_or_none()
        if report is None:
            raise ValueError("Ҳисоботи имрӯза ёфт нашуд. Аввал 'Оғози рӯз'-ро иҷро кунед.")

        sale = Sale(employee_id=employee_id, quantity=quantity, sale_date=today)
        session.add(sale)

        report.sold += quantity

        await session.commit()
        await session.refresh(report)
        await session.refresh(sale)
        logger.info(f"Фурӯш сабт шуд: {sale}")
        return report, sale


async def end_day(remaining: int) -> DailyReport:
    """Анҷоми рӯз: сабт кардани миқдори воқеии боқимонда."""
    today = date.today()
    async with async_session() as session:
        result = await session.execute(
            select(DailyReport).where(DailyReport.report_date == today)
        )
        report = result.scalar_one_or_none()
        if report is None:
            raise ValueError("Ҳисоботи имрӯза ёфт нашуд. Аввал 'Оғози рӯз'-ро иҷро кунед.")

        report.remaining = remaining
        report.is_closed = True

        await session.commit()
        await session.refresh(report)
        logger.info(f"Анҷоми рӯз сабт шуд: {report}")
        return report


async def get_month_reports(year: int, month: int) -> Sequence[DailyReport]:
    async with async_session() as session:
        result = await session.execute(
            select(DailyReport)
            .where(
                extract("year", DailyReport.report_date) == year,
                extract("month", DailyReport.report_date) == month,
            )
            .order_by(DailyReport.report_date)
        )
        return result.scalars().all()


async def get_month_summary(year: int, month: int) -> dict:
    """Ҷамъбасти моҳ: умумии пухта шуда, фурӯхта шуда ва боқимонда дар охири моҳ."""
    reports = await get_month_reports(year, month)
    total_cooked = sum(r.today_cooked for r in reports)
    total_sold = sum(r.sold for r in reports)
    last_remaining = reports[-1].remaining if reports else 0
    return {
        "days": len(reports),
        "total_cooked": total_cooked,
        "total_sold": total_sold,
        "last_remaining": last_remaining,
        "reports": reports,
    }


async def get_all_reports() -> Sequence[DailyReport]:
    async with async_session() as session:
        result = await session.execute(
            select(DailyReport).order_by(DailyReport.report_date)
        )
        return result.scalars().all()


async def get_sales_for_date(report_date: date) -> Sequence[Sale]:
    async with async_session() as session:
        result = await session.execute(
            select(Sale).where(Sale.sale_date == report_date).order_by(Sale.time)
        )
        return result.scalars().all()
