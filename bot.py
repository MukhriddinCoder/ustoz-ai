from __future__ import annotations

import asyncio
import logging
import sys
from logging.handlers import RotatingFileHandler

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, ErrorEvent

from app import db, webstatus
from app.config import settings
from app.handlers import build_routers
from app.middlewares import UserContextMiddleware
from app.services import media, openrouter

log = logging.getLogger("ustoz")

COMMANDS = [
    BotCommand(command="new", description="Yangi dars materiali yaratish"),
    BotCommand(command="library", description="Mening materiallarim"),
    BotCommand(command="settings", description="Sozlamalar"),
    BotCommand(command="help", description="Yordam"),
    BotCommand(command="cancel", description="Amalni bekor qilish"),
    BotCommand(command="id", description="Telegram ID ni ko'rsatish"),
]


def configure_logging() -> None:
    settings.ensure_dirs()
    level = getattr(logging, settings.log_level, logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = RotatingFileHandler(
        settings.log_path,
        maxBytes=3 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


async def on_startup(bot: Bot) -> None:
    cfg = await openrouter.load_config()
    me = await bot.get_me()
    webstatus.STATUS.bot_username = me.username or ""
    webstatus.STATUS.bot_id = me.id
    webstatus.STATUS.ai_ready = cfg.ready
    webstatus.STATUS.ai_images = bool(cfg.ai_images and cfg.image_model)
    log.info("Bot ishga tushdi: @%s (id=%s)", me.username, me.id)
    log.info(
        "AI: model=%s | kalit=%s | AI rasmlar=%s",
        cfg.text_model,
        "bor" if cfg.ready else "yo'q",
        "yoqilgan" if (cfg.ai_images and cfg.image_model) else "o'chirilgan",
    )
    await asyncio.to_thread(media.cleanup_tmp, 48)
    try:
        await db.cleanup_usage(120)
    except Exception:
        log.exception("Eski usage yozuvlarini tozalashda xatolik")
    try:
        await bot.set_my_commands(COMMANDS)
    except Exception:
        log.exception("Bot buyruqlarini o'rnatib bo'lmadi")


async def on_shutdown() -> None:
    log.info("Bot to'xtatilmoqda...")


async def on_error(event: ErrorEvent) -> bool:
    log.error(
        "Update bilan ishlashda xatolik: %s",
        event.exception,
        exc_info=event.exception,
    )
    return True


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    dp.errors.register(on_error)

    context = UserContextMiddleware()
    dp.message.middleware(context)
    dp.callback_query.middleware(context)

    for router in build_routers():
        dp.include_router(router)
    return dp


async def main() -> None:
    configure_logging()

    if not settings.bot_token or ":" not in settings.bot_token:
        log.error(
            "BOT_TOKEN topilmadi yoki noto'g'ri. "
            "Iltimos, .env faylida BOT_TOKEN ni to'ldiring "
            "(.env.example namuna sifatida ishlatiladi)."
        )
        raise SystemExit(1)

    settings.ensure_dirs()
    await db.init()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML,
            link_preview_is_disabled=True,
        ),
    )
    dp = build_dispatcher()
    try:
        status_runner = await webstatus.start_status_server()
    except OSError as exc:
        log.error(
            "Status serverini ishga tushirib bo'lmadi (PORT=%s): %s",
            settings.port,
            exc,
        )
        await bot.session.close()
        await openrouter.close()
        await db.close()
        raise SystemExit(1)

    try:
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
            polling_timeout=30,
        )
    except TelegramUnauthorizedError:
        log.error("BOT_TOKEN noto'g'ri yoki bekor qilingan. @BotFather dan yangi token oling.")
        raise SystemExit(1)
    finally:
        await webstatus.stop_status_server(status_runner)
        try:
            await bot.session.close()
        except Exception:
            log.exception("Bot sessiyasini yopishda xatolik")
        await openrouter.close()
        await db.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("Dastur to'xtatildi.")
