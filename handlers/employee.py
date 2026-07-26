"""
handlers/employee.py
Handler-ҳои амалиёти корманд:
    - 🍽 Оғози рӯз (пухта шуд)
    - ✅ Фурӯш
    - 📦 Боқимонда (ҳисоби зинда)
    - 📊 Ҳисоботи имрӯз
    - 🌙 Анҷоми рӯз
"""

import logging
from datetime import date

from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from database import (
    start_day,
    register_sale,
    end_day,
    get_report_by_date,
    get_all_admins,
)
from models import User
from states import CookingStates, SaleStates, EndDayStates
from keyboards.employee_kb import (
    employee_main_menu,
    cancel_keyboard,
    BTN_COOKED,
    BTN_SOLD,
    BTN_REMAINING,
    BTN_TODAY_REPORT,
    BTN_END_DAY,
)
from utils.formatting import (
    format_start_day_report,
    format_start_day_employee,
    format_sale_employee,
    format_sale_admin,
    format_end_day_admin,
    format_daily_report_admin,
)

logger = logging.getLogger(__name__)
router = Router(name="employee")


def _employee_guard(db_user: User | None) -> bool:
    """Санҷиши он, ки корбар корманди фаъол аст ё не."""
    return db_user is not None and db_user.is_active


async def _notify_admins(bot: Bot, text: str) -> None:
    """Фиристодани ҳисобот ба ҳамаи админҳои фаъол."""
    admins = await get_all_admins()
    for admin in admins:
        try:
            await bot.send_message(admin.telegram_id, text)
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Хатогӣ дар фиристодан ба админ {admin.telegram_id}: {exc}")


# =========================================================
#  ОҒОЗИ РӮЗ (Пухта шуд)
# =========================================================

@router.message(F.text == BTN_COOKED)
async def ask_cooked_amount(message: Message, state: FSMContext, db_user: User | None) -> None:
    if not _employee_guard(db_user):
        return
    await state.set_state(CookingStates.waiting_for_cooked_amount)
    await message.answer("Имрӯз чанд самбуса пухтед?", reply_markup=cancel_keyboard())


@router.message(CookingStates.waiting_for_cooked_amount, F.text)
async def process_cooked_amount(message: Message, state: FSMContext, bot: Bot) -> None:
    text = message.text.strip()
    if not text.isdigit():
        await message.answer("⚠️ Лутфан танҳо рақам ворид кунед. Масалан: 150")
        return

    cooked_amount = int(text)
    if cooked_amount <= 0:
        await message.answer("⚠️ Миқдор бояд аз сифр зиёд бошад.")
        return

    report = await start_day(cooked_amount)
    await state.clear()

    await message.answer(format_start_day_employee(report), reply_markup=employee_main_menu())
    await _notify_admins(bot, format_start_day_report(report))


# =========================================================
#  ФУРӮШ
# =========================================================

@router.message(F.text == BTN_SOLD)
async def ask_sale_amount(message: Message, state: FSMContext, db_user: User | None) -> None:
    if not _employee_guard(db_user):
        return

    today_report = await get_report_by_date(date.today())
    if today_report is None:
        await message.answer(
            "⚠️ Имрӯз ҳанӯз 'Оғози рӯз' иҷро нашудааст.\n"
            "Лутфан аввал тугмаи '🍽 Имрӯз пухта шуд'-ро пахш кунед.",
            reply_markup=employee_main_menu(),
        )
        return

    await state.set_state(SaleStates.waiting_for_sale_amount)
    await message.answer("Чанд дона фурӯхта шуд?", reply_markup=cancel_keyboard())


@router.message(SaleStates.waiting_for_sale_amount, F.text)
async def process_sale_amount(
    message: Message, state: FSMContext, bot: Bot, db_user: User
) -> None:
    text = message.text.strip()
    if not text.isdigit():
        await message.answer("⚠️ Лутфан танҳо рақам ворид кунед. Масалан: 4")
        return

    quantity = int(text)
    if quantity <= 0:
        await message.answer("⚠️ Миқдор бояд аз сифр зиёд бошад.")
        return

    today_report = await get_report_by_date(date.today())
    if today_report is None:
        await state.clear()
        await message.answer(
            "⚠️ Хатогӣ: ҳисоботи имрӯза ёфт нашуд.", reply_markup=employee_main_menu()
        )
        return

    current_stock = today_report.current_stock()
    if quantity > current_stock:
        await message.answer(
            f"⚠️ Миқдори дархостшуда аз мавҷудаи анбор зиёд аст.\n"
            f"Дар анбор ҳозира: {current_stock} дона.\n"
            "Лутфан миқдори дурустро ворид кунед."
        )
        return

    report, sale = await register_sale(db_user.id, quantity)
    await state.clear()

    remaining_stock = report.current_stock()
    await message.answer(
        format_sale_employee(quantity, remaining_stock), reply_markup=employee_main_menu()
    )
    await _notify_admins(bot, format_sale_admin(quantity, remaining_stock, db_user))


# =========================================================
#  БОҚИМОНДА (ҳисоби зинда)
# =========================================================

@router.message(F.text == BTN_REMAINING)
async def show_remaining(message: Message, db_user: User | None) -> None:
    if not _employee_guard(db_user):
        return

    today_report = await get_report_by_date(date.today())
    if today_report is None:
        await message.answer("⚠️ Имрӯз ҳанӯз 'Оғози рӯз' иҷро нашудааст.")
        return

    await message.answer(f"📦 Ҳозира дар анбор:\n\n{today_report.current_stock()} дона")


# =========================================================
#  ҲИСОБОТИ ИМРӮЗ (барои корманд)
# =========================================================

@router.message(F.text == BTN_TODAY_REPORT)
async def show_today_report(message: Message, db_user: User | None) -> None:
    if not _employee_guard(db_user):
        return

    today_report = await get_report_by_date(date.today())
    await message.answer(format_daily_report_admin(today_report, "📊 Ҳисоботи имрӯз"))


# =========================================================
#  АНҶОМИ РӮЗ
# =========================================================

@router.message(F.text == BTN_END_DAY)
async def ask_end_day_amount(message: Message, state: FSMContext, db_user: User | None) -> None:
    if not _employee_guard(db_user):
        return

    today_report = await get_report_by_date(date.today())
    if today_report is None:
        await message.answer(
            "⚠️ Имрӯз ҳанӯз 'Оғози рӯз' иҷро нашудааст.", reply_markup=employee_main_menu()
        )
        return

    await state.set_state(EndDayStates.waiting_for_remaining_amount)
    await message.answer("Чанд самбуса воқеан боқӣ монд?", reply_markup=cancel_keyboard())


@router.message(EndDayStates.waiting_for_remaining_amount, F.text)
async def process_end_day_amount(message: Message, state: FSMContext, bot: Bot) -> None:
    text = message.text.strip()
    if not text.isdigit():
        await message.answer("⚠️ Лутфан танҳо рақам ворид кунед. Масалан: 18")
        return

    remaining = int(text)
    if remaining < 0:
        await message.answer("⚠️ Миқдор наметавонад манфӣ бошад.")
        return

    report = await end_day(remaining)
    await state.clear()

    await message.answer(
        f"✅ Рӯз хотима ёфт.\n\nБоқӣ монд: {remaining} дона",
        reply_markup=employee_main_menu(),
    )
    await _notify_admins(bot, format_end_day_admin(report))
