"""
handlers/common.py
Handler-ҳои умумӣ: /start ва санҷиши дастрасӣ.

Мантиқ:
    - Агар telegram_id дар ADMIN_IDS (аз .env) бошад ва дар база сабт набошад,
      автоматӣ ҳамчун Admin сабт мешавад.
    - Дигар корбарон танҳо тавассути админ (тугмаи 'Илова') илова карда мешаванд.
    - Агар корбар дар база вуҷуд надошта бошад -> дастрасӣ рад мешавад.
"""

import logging

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message

from database import get_user_by_telegram_id, create_user
from models import RoleEnum, User
from config import ADMIN_IDS
from keyboards.employee_kb import employee_main_menu
from keyboards.admin_kb import admin_main_menu

logger = logging.getLogger(__name__)
router = Router(name="common")


@router.message(CommandStart())
async def cmd_start(message: Message, db_user: User | None) -> None:
    """Ҷавоб ба фармони /start."""
    telegram_id = message.from_user.id
    fullname = message.from_user.full_name

    # Агар корбар аллакай сабт шуда бошад
    if db_user is not None and db_user.is_active:
        if db_user.role == RoleEnum.ADMIN:
            await message.answer(
                f"Хуш омадед, {db_user.fullname}! 👋\n\nШумо ҳамчун *Админ* ворид шудед.",
                reply_markup=admin_main_menu(),
                parse_mode="Markdown",
            )
        else:
            await message.answer(
                f"Хуш омадед, {db_user.fullname}! 👋\n\nШумо ҳамчун *Корманд* ворид шудед.",
                reply_markup=employee_main_menu(),
                parse_mode="Markdown",
            )
        return

    # Агар корбар дар рӯйхати ADMIN_IDS-и .env бошад -> автоматӣ сабти админ
    if telegram_id in ADMIN_IDS:
        new_admin = await create_user(telegram_id, fullname, RoleEnum.ADMIN)
        await message.answer(
            f"Хуш омадед, {new_admin.fullname}! 👋\n\n"
            "Шумо ҳамчун *Админи асосӣ* сабт шудед.",
            reply_markup=admin_main_menu(),
            parse_mode="Markdown",
        )
        logger.info(f"Админи нав автоматӣ сабт шуд: {new_admin}")
        return

    # Корбари номаълум — дастрасӣ рад карда мешавад
    await message.answer(
        "⛔️ Шумо дастрасӣ ба ин бот надоред.\n\n"
        "Лутфан бо админи дӯкон тамос гиред, то шуморо ҳамчун корманд илова кунад.\n\n"
        f"ID-и шумо: `{telegram_id}`",
        parse_mode="Markdown",
    )
    logger.warning(f"Корбари номаълум кӯшиши воридшавӣ кард: {telegram_id} ({fullname})")


@router.message(F.text == "❌ Бекор кардан")
async def cancel_any_state(message: Message, state, db_user: User | None) -> None:
    """Бекор кардани ҳар гуна FSM state ва баргашт ба менюи асосӣ."""
    await state.clear()
    if db_user and db_user.role == RoleEnum.ADMIN:
        await message.answer("Амал бекор карда шуд.", reply_markup=admin_main_menu())
    else:
        await message.answer("Амал бекор карда шуд.", reply_markup=employee_main_menu())
