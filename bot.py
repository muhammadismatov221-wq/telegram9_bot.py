"""
bot.py
Нуқтаи асосии оғози бот (entry point).

Барои иҷро:
    python bot.py
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN
from database import init_db
from utils.logger import setup_logging
from middlewares.role_middleware import RoleMiddleware

from handlers import common, employee, admin

logger = logging.getLogger(__name__)


async def main() -> None:
    setup_logging()
    logger.info("Оғози бот...")

    await init_db()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Миёнарав барои муайян кардани нақши корбар (admin / employee)
    dp.message.middleware(RoleMiddleware())
    dp.callback_query.middleware(RoleMiddleware())

    # Феҳристи routers. Тартиб муҳим аст: common пеш аз дигарон.
    dp.include_router(common.router)
    dp.include_router(admin.router)
    dp.include_router(employee.router)

    # Хориҷ кардани паёмҳои кӯҳна ва оғози polling
    await bot.delete_webhook(drop_pending_updates=True)

    logger.info("Бот бомуваффақият оғоз шуд ва омодаи қабули паёмҳо аст.")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот хомӯш карда шуд.")
