"""
states/states.py
Ҳамаи ҳолатҳои FSM (Finite State Machine), ки барои муколамаи бот бо корбар
лозиманд.
"""

from aiogram.fsm.state import State, StatesGroup


class CookingStates(StatesGroup):
    """Ҳолати 'Оғози рӯз' — вуруди миқдори пухташуда."""
    waiting_for_cooked_amount = State()


class SaleStates(StatesGroup):
    """Ҳолати 'Фурӯш' — вуруди миқдори фурӯхташуда."""
    waiting_for_sale_amount = State()


class EndDayStates(StatesGroup):
    """Ҳолати 'Анҷоми рӯз' — вуруди миқдори воқеии боқимонда."""
    waiting_for_remaining_amount = State()


class AddEmployeeStates(StatesGroup):
    """Ҳолатҳои иловаи корманди нав аз ҷониби админ."""
    waiting_for_forward_or_id = State()
    waiting_for_fullname = State()


class RemoveEmployeeStates(StatesGroup):
    """Ҳолати тасдиқи нест кардани корманд."""
    waiting_for_confirmation = State()


class SearchReportStates(StatesGroup):
    """Ҳолати ҷустуҷӯи ҳисобот аз рӯйи сана."""
    waiting_for_date = State()
