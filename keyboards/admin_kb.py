"""
keyboards/admin_kb.py
Клавиатураҳои панели админ.
"""

from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

from models import User


BTN_TODAY = "📊 Имрӯз"
BTN_YESTERDAY = "📅 Дирӯз"
BTN_MONTH = "📆 Моҳ"
BTN_EMPLOYEES = "👥 Кормандон"
BTN_ADD = "➕ Илова"
BTN_REMOVE = "❌ Нест"
BTN_EXCEL = "📤 Excel"
BTN_SEARCH = "🔍 Ҷустуҷӯ аз рӯйи сана"


def admin_main_menu() -> ReplyKeyboardMarkup:
    """Менюи асосии админ."""
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text=BTN_TODAY), KeyboardButton(text=BTN_YESTERDAY))
    builder.row(KeyboardButton(text=BTN_MONTH), KeyboardButton(text=BTN_EMPLOYEES))
    builder.row(KeyboardButton(text=BTN_ADD), KeyboardButton(text=BTN_REMOVE))
    builder.row(KeyboardButton(text=BTN_EXCEL), KeyboardButton(text=BTN_SEARCH))
    return builder.as_markup(resize_keyboard=True)


def cancel_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="❌ Бекор кардан"))
    return builder.as_markup(resize_keyboard=True)


def employees_list_inline(employees: list[User]) -> InlineKeyboardMarkup:
    """Рӯйхати инлайн-тугмаҳо барои интихоби корманд ҷиҳати нест кардан."""
    builder = InlineKeyboardBuilder()
    for emp in employees:
        builder.row(
            InlineKeyboardButton(
                text=f"{emp.fullname} (ID: {emp.telegram_id})",
                callback_data=f"remove_emp:{emp.telegram_id}",
            )
        )
    builder.row(InlineKeyboardButton(text="⬅️ Бекор кардан", callback_data="remove_emp:cancel"))
    return builder.as_markup()


def confirm_remove_inline(telegram_id: int) -> InlineKeyboardMarkup:
    """Тасдиқи ниҳоии нест кардани корманд."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Бале, нест кун", callback_data=f"confirm_remove:{telegram_id}"),
        InlineKeyboardButton(text="❌ Не, бекор", callback_data="confirm_remove:cancel"),
    )
    return builder.as_markup()
