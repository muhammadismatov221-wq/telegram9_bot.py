"""
keyboards/employee_kb.py
Клавиатураи (менюи) асосии корманд.
"""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder


BTN_COOKED = "🍽 Имрӯз пухта шуд"
BTN_SOLD = "✅ Самбуса фурӯхта шуд"
BTN_REMAINING = "📦 Боқимонда"
BTN_TODAY_REPORT = "📊 Ҳисоботи имрӯз"
BTN_END_DAY = "🌙 Анҷоми рӯз"


def employee_main_menu() -> ReplyKeyboardMarkup:
    """Менюи асосии корманд."""
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text=BTN_COOKED), KeyboardButton(text=BTN_SOLD))
    builder.row(KeyboardButton(text=BTN_REMAINING), KeyboardButton(text=BTN_TODAY_REPORT))
    builder.row(KeyboardButton(text=BTN_END_DAY))
    return builder.as_markup(resize_keyboard=True)


def cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатураи бекоркунӣ, вақте ки корманд дар миёни вуруди рақам аст."""
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="❌ Бекор кардан"))
    return builder.as_markup(resize_keyboard=True)
