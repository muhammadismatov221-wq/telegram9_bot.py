"""
middlewares/role_middleware.py
Ин миёнарав (middleware) барои ҳар update корбарро аз база меёбад ва
объекти User-ро ба дохили handler-ҳо тавассути 'data' медиҳад.

Ин имкон медиҳад, ки дар ҳар handler лозим набошад бори дигар базаро
пурсуҷӯ кунем — 'data["user"]' аллакай омода аст.
"""

import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser

from database import get_user_by_telegram_id
from config import ADMIN_IDS

logger = logging.getLogger(__name__)


class RoleMiddleware(BaseMiddleware):
    """Миёнарав барои муайян кардани нақши корбар пеш аз ҳар handler."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")

        if tg_user is not None:
            db_user = await get_user_by_telegram_id(tg_user.id)
            data["db_user"] = db_user
            data["is_admin"] = bool(
                (db_user and db_user.role.value == "admin" and db_user.is_active)
                or tg_user.id in ADMIN_IDS
            )
        else:
            data["db_user"] = None
            data["is_admin"] = False

        return await handler(event, data)
