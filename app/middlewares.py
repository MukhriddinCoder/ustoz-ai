from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.filters import BaseFilter
from aiogram.types import TelegramObject

from . import db

log = logging.getLogger(__name__)


class UserContextMiddleware(BaseMiddleware):
    """Har bir update uchun foydalanuvchini bazadan olib, handlerga uzatadi."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is not None:
            try:
                user = await db.touch_user(tg_user)
                data["user"] = user
                data["is_admin"] = bool(user["is_admin"])
            except Exception:
                log.exception("Foydalanuvchini bazaga yozishda xatolik")
        return await handler(event, data)


class AdminFilter(BaseFilter):
    async def __call__(self, event: TelegramObject, **kwargs: Any) -> bool:
        user = getattr(event, "from_user", None)
        if user is None:
            return False
        return await db.is_admin(user.id)
