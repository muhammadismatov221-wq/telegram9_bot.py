"""
models/models.py
Моделҳои SQLAlchemy барои базаи маълумот.

Ҷадвалҳо:
    - Users        -> кормандон ва админҳо
    - DailyReports -> ҳисоботи ҳаррӯзаи дӯкон (пухта шуд / фурӯхта шуд / боқӣ монд)
    - Sales        -> ҳар як амали фурӯш ба таври ҷудогона сабт мешавад
"""

import enum
from datetime import datetime, date

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Синфи асосии заминавӣ барои ҳамаи моделҳо."""
    pass


class RoleEnum(str, enum.Enum):
    """Нақшҳои корбарон дар система."""
    ADMIN = "admin"
    EMPLOYEE = "employee"


class User(Base):
    """
    Ҷадвали корбарон: админҳо ва кормандон.
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    fullname: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[RoleEnum] = mapped_column(Enum(RoleEnum), nullable=False, default=RoleEnum.EMPLOYEE)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    sales: Mapped[list["Sale"]] = relationship(back_populates="employee", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User id={self.id} telegram_id={self.telegram_id} role={self.role}>"


class DailyReport(Base):
    """
    Ҷадвали ҳисоботи ҳаррӯза.
    Барои ҳар як сана танҳо як сабт вуҷуд дорад (UniqueConstraint).
    """
    __tablename__ = "daily_reports"
    __table_args__ = (UniqueConstraint("report_date", name="uq_daily_report_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    yesterday_remaining: Mapped[int] = mapped_column(Integer, default=0)   # боқимондаи дирӯз
    today_cooked: Mapped[int] = mapped_column(Integer, default=0)         # имрӯз пухта шуд
    total: Mapped[int] = mapped_column(Integer, default=0)                # ҳамагӣ барои фурӯш
    sold: Mapped[int] = mapped_column(Integer, default=0)                 # фурӯхта шуд (ҷамъ)
    remaining: Mapped[int] = mapped_column(Integer, default=0)            # боқӣ монд (дар анҷоми рӯз)

    is_closed: Mapped[bool] = mapped_column(default=False)  # оё рӯз хотима ёфтааст

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def current_stock(self) -> int:
        """Миқдори ҳозираи мавҷуда барои фурӯш (ҳисоби зинда, на 'remaining'-и дастӣ)."""
        return self.total - self.sold

    def __repr__(self) -> str:
        return f"<DailyReport date={self.report_date} total={self.total} sold={self.sold}>"


class Sale(Base):
    """
    Ҷадвали ҳар як амали фурӯш.
    Ҳар маротиба, ки корманд тугмаи 'Самбуса фурӯхта шуд'-ро пахш мекунад,
    як сабти нав дар ин ҷадвал сабт мешавад.
    """
    __tablename__ = "sales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    sale_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    time: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    employee: Mapped["User"] = relationship(back_populates="sales")

    def __repr__(self) -> str:
        return f"<Sale id={self.id} employee_id={self.employee_id} qty={self.quantity}>"
