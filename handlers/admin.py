"""
handlers/admin.py
Handler-ҳои панели админ:
    - 📊 Ҳисоботи имрӯз / 📅 Дирӯз / 📆 Моҳ
    - 👥 Рӯйхати кормандон
    - ➕ Илова кардани корманд / ❌ Нест кардани корманд
    - 📤 Экспорт ба Excel
    - 🔍 Ҷустуҷӯи ҳисобот аз рӯйи сана
"""

import logging
from datetime import date, timedelta

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, FSInputFile

from database import (
    get_report_by_date,
    get_month_summary,
    get_all_employees,
    create_user,
    deactivate_user,
    get_user_by_telegram_id,
    get_all_reports,
)
from models import RoleEnum
from states import AddEmployeeStates, RemoveEmployeeStates, SearchReportStates
from keyboards.admin_kb import (
    admin_main_menu,
    cancel_keyboard,
    employees_list_inline,
    confirm_remove_inline,
    BTN_TODAY,
    BTN_YESTERDAY,
    BTN_MONTH,
    BTN_EMPLOYEES,
    BTN_ADD,
    BTN_REMOVE,
    BTN_EXCEL,
    BTN_SEARCH,
)
from utils.formatting import format_daily_report_admin, format_month_summary
from utils.excel_export import export_reports_to_excel

logger = logging.getLogger(__name__)
router = Router(name="admin")


def _admin_guard(is_admin: bool) -> bool:
    return is_admin


# =========================================================
#  ҲИСОБОТИ ИМРӮЗ / ДИРӮЗ / МОҲ
# =========================================================

@router.message(F.text == BTN_TODAY)
async def report_today(message: Message, is_admin: bool) -> None:
    if not _admin_guard(is_admin):
        return
    report = await get_report_by_date(date.today())
    await message.answer(format_daily_report_admin(report, "📊 Ҳисоботи имрӯз"))


@router.message(F.text == BTN_YESTERDAY)
async def report_yesterday(message: Message, is_admin: bool) -> None:
    if not _admin_guard(is_admin):
        return
    yesterday = date.today() - timedelta(days=1)
    report = await get_report_by_date(yesterday)
    await message.answer(format_daily_report_admin(report, "📅 Ҳисоботи дирӯз"))


@router.message(F.text == BTN_MONTH)
async def report_month(message: Message, is_admin: bool) -> None:
    if not _admin_guard(is_admin):
        return
    today = date.today()
    summary = await get_month_summary(today.year, today.month)
    await message.answer(format_month_summary(today.year, today.month, summary))


# =========================================================
#  РӮЙХАТИ КОРМАНДОН
# =========================================================

@router.message(F.text == BTN_EMPLOYEES)
async def list_employees(message: Message, is_admin: bool) -> None:
    if not _admin_guard(is_admin):
        return
    employees = await get_all_employees()
    if not employees:
        await message.answer("👥 Ҳоло ягон корманд сабт нашудааст.")
        return

    lines = ["👥 Рӯйхати кормандон:\n"]
    for idx, emp in enumerate(employees, start=1):
        lines.append(f"{idx}. {emp.fullname} — ID: {emp.telegram_id}")
    await message.answer("\n".join(lines))


# =========================================================
#  ИЛОВА КАРДАНИ КОРМАНД
# =========================================================

@router.message(F.text == BTN_ADD)
async def start_add_employee(message: Message, state: FSMContext, is_admin: bool) -> None:
    if not _admin_guard(is_admin):
        return
    await state.set_state(AddEmployeeStates.waiting_for_forward_or_id)
    await message.answer(
        "Барои иловаи корманди нав:\n\n"
        "1️⃣ Паёми кормандро ба ин ҷо форвард (forward) кунед,\n"
        "ё\n"
        "2️⃣ ID-и Telegram-и ӯро дастӣ ворид кунед (рақам).",
        reply_markup=cancel_keyboard(),
    )


@router.message(AddEmployeeStates.waiting_for_forward_or_id)
async def process_forward_or_id(message: Message, state: FSMContext) -> None:
    telegram_id: int | None = None

    if message.forward_from:
        telegram_id = message.forward_from.id
    elif message.text and message.text.strip().isdigit():
        telegram_id = int(message.text.strip())

    if telegram_id is None:
        await message.answer(
            "⚠️ Натавонистам ID-ро муайян кунам.\n"
            "Лутфан паёми кормандро форвард кунед ё ID-ро ҳамчун рақам ворид кунед."
        )
        return

    existing = await get_user_by_telegram_id(telegram_id)
    if existing and existing.is_active:
        await state.clear()
        await message.answer(
            f"⚠️ Ин корбар аллакай сабт шудааст: {existing.fullname} ({existing.role.value}).",
            reply_markup=admin_main_menu(),
        )
        return

    await state.update_data(new_employee_telegram_id=telegram_id)
    await state.set_state(AddEmployeeStates.waiting_for_fullname)
    await message.answer("Номи пурраи кормандро ворид кунед:")


@router.message(AddEmployeeStates.waiting_for_fullname, F.text)
async def process_fullname(message: Message, state: FSMContext) -> None:
    fullname = message.text.strip()
    if len(fullname) < 2:
        await message.answer("⚠️ Лутфан номи дурустро ворид кунед.")
        return

    data = await state.get_data()
    telegram_id = data["new_employee_telegram_id"]

    new_employee = await create_user(telegram_id, fullname, RoleEnum.EMPLOYEE)
    await state.clear()

    await message.answer(
        f"✅ Корманди нав илова шуд:\n\n{new_employee.fullname} (ID: {new_employee.telegram_id})\n\n"
        "Ба ӯ гӯед, ки /start-ро дар бот пахш кунад.",
        reply_markup=admin_main_menu(),
    )
    logger.info(f"Админ корманди нав илова кард: {new_employee}")


# =========================================================
#  НЕСТ КАРДАНИ КОРМАНД
# =========================================================

@router.message(F.text == BTN_REMOVE)
async def start_remove_employee(message: Message, is_admin: bool) -> None:
    if not _admin_guard(is_admin):
        return
    employees = await get_all_employees()
    if not employees:
        await message.answer("👥 Ҳоло ягон корманд сабт нашудааст.")
        return
    await message.answer(
        "Корманди мехостаатонро нест кунед, интихоб намоед:",
        reply_markup=employees_list_inline(list(employees)),
    )


@router.callback_query(F.data.startswith("remove_emp:"))
async def select_employee_to_remove(callback: CallbackQuery) -> None:
    payload = callback.data.split(":", 1)[1]

    if payload == "cancel":
        await callback.message.edit_text("Бекор карда шуд.")
        await callback.answer()
        return

    telegram_id = int(payload)
    employee = await get_user_by_telegram_id(telegram_id)
    if not employee:
        await callback.message.edit_text("⚠️ Корманд ёфт нашуд.")
        await callback.answer()
        return

    await callback.message.edit_text(
        f"Оё мутмаин ҳастед, ки мехоҳед '{employee.fullname}'-ро нест кунед?",
    )
    await callback.message.answer(
        "Тасдиқ кунед:", reply_markup=confirm_remove_inline(telegram_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_remove:"))
async def confirm_remove_employee(callback: CallbackQuery) -> None:
    payload = callback.data.split(":", 1)[1]

    if payload == "cancel":
        await callback.message.edit_text("Бекор карда шуд.")
        await callback.answer()
        return

    telegram_id = int(payload)
    success = await deactivate_user(telegram_id)

    if success:
        await callback.message.edit_text("✅ Корманд бо муваффақият нест карда шуд.")
        logger.info(f"Админ корманди {telegram_id}-ро нест кард.")
    else:
        await callback.message.edit_text("⚠️ Хатогӣ рух дод. Корманд ёфт нашуд.")

    await callback.answer()


# =========================================================
#  ЭКСПОРТ БА EXCEL
# =========================================================

@router.message(F.text == BTN_EXCEL)
async def export_excel(message: Message, is_admin: bool) -> None:
    if not _admin_guard(is_admin):
        return

    reports = await get_all_reports()
    if not reports:
        await message.answer("⚠️ Ҳанӯз ягон ҳисобот вуҷуд надорад.")
        return

    await message.answer("⏳ Файли Excel омода мешавад...")
    filepath = export_reports_to_excel(list(reports))

    document = FSInputFile(filepath)
    await message.answer_document(document, caption="📤 Ҳисоботи пурра дар формати Excel")


# =========================================================
#  ҶУСТУҶӮ АЗ РӮЙИ САНА
# =========================================================

@router.message(F.text == BTN_SEARCH)
async def start_search_report(message: Message, state: FSMContext, is_admin: bool) -> None:
    if not _admin_guard(is_admin):
        return
    await state.set_state(SearchReportStates.waiting_for_date)
    await message.answer(
        "Санаро ворид кунед (масалан: 25.07.2026):", reply_markup=cancel_keyboard()
    )


@router.message(SearchReportStates.waiting_for_date, F.text)
async def process_search_date(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    try:
        target_date = date.fromisoformat(
            "-".join(reversed(text.split(".")))
        ) if "." in text else date.fromisoformat(text)
    except ValueError:
        await message.answer("⚠️ Формати сана нодуруст аст. Мисол: 25.07.2026")
        return

    report = await get_report_by_date(target_date)
    await state.clear()
    await message.answer(
        format_daily_report_admin(report, f"🔍 Ҳисобот"), reply_markup=admin_main_menu()
    )
