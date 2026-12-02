from __future__ import annotations

import asyncio
import logging
from typing import Any

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db, webstatus
from ..config import settings
from ..keyboards import (
    BTN_ADMIN,
    MENU_TEXTS,
    admin_ai_kb,
    admin_home_kb,
    admin_models_kb,
    back_admin_kb,
    broadcast_confirm_kb,
    cancel_menu,
    main_menu,
)
from ..middlewares import AdminFilter
from ..services import openrouter
from ..services.openrouter import AIError
from ..states import AdminFlow
from ..texts import (
    ADMIN_AI,
    ADMIN_AI_IMAGES_OFF,
    ADMIN_AI_IMAGES_ON,
    ADMIN_BROADCAST_ASK,
    ADMIN_BROADCAST_DONE,
    ADMIN_BROADCAST_PREVIEW,
    ADMIN_BROADCAST_RUNNING,
    ADMIN_GRANT_USAGE,
    ADMIN_GRANTED,
    ADMIN_IMAGE_MODEL_ASK,
    ADMIN_IMAGE_MODEL_INVALID,
    ADMIN_IMAGE_MODEL_SET,
    ADMIN_KEY_ASK,
    ADMIN_KEY_BAD,
    ADMIN_KEY_CHECK_FAIL,
    ADMIN_KEY_INVALID,
    ADMIN_KEY_OK,
    ADMIN_KEY_SAVED,
    ADMIN_LIMIT_ASK,
    ADMIN_LIMIT_INVALID,
    ADMIN_LIMIT_SET,
    ADMIN_MODEL,
    ADMIN_MODEL_ASK,
    ADMIN_MODEL_INVALID,
    ADMIN_MODEL_SET,
    ADMIN_REVOKED,
    ADMIN_STATS,
    ADMIN_TITLE,
    ADMIN_USER_NOT_FOUND,
    ADMIN_USERS_TITLE,
    esc,
)

log = logging.getLogger(__name__)
router = Router(name="admin")
router.message.filter(AdminFilter())
router.callback_query.filter(AdminFilter())

CUSTOM_MODELS = {
    "flash": "google/gemini-3.5-flash",
    "lite": "google/gemini-3.1-flash-lite",
    "pro": "google/gemini-3.1-pro-preview",
}


def _mask_key(key: str) -> str:
    if not key:
        return "kiritilmagan"
    if len(key) <= 14:
        return key[:4] + "…"
    return f"{key[:8]}…{key[-4:]}"


async def _admin_home_text() -> str:
    stats = await db.stats()
    cfg = await openrouter.load_config()
    top = "\n".join(
        f"• {esc(subject)} — <b>{count}</b>" for subject, count in stats["top_subjects"]
    ) or "—"
    text = ADMIN_STATS.format(
        users=stats["users"],
        onboarded=stats["onboarded"],
        admins=stats["admins"],
        materials=stats["materials"],
        today=stats["materials_today"],
        week=stats["materials_week"],
        top=top,
        model=esc(cfg.text_model),
        key_status="✅ bor" if cfg.ready else "❌ yo'q",
    )
    return f"{ADMIN_TITLE}\n\n{text}"


async def _ai_text() -> str:
    cfg = await openrouter.load_config()
    limit = await db.get_daily_limit()
    return ADMIN_AI.format(
        key=esc(_mask_key(cfg.api_key)),
        text_model=esc(cfg.text_model),
        image_model=esc(cfg.image_model or "—"),
        images_status=ADMIN_AI_IMAGES_ON if cfg.ai_images else ADMIN_AI_IMAGES_OFF,
        limit=limit,
    )


async def _show_home(target: Message, *, edit: bool) -> None:
    text = await _admin_home_text()
    if edit:
        try:
            await target.edit_text(text, reply_markup=admin_home_kb())
            return
        except Exception:
            pass
    await target.answer(text, reply_markup=admin_home_kb())


async def _show_ai(target: Message, *, edit: bool) -> None:
    cfg = await openrouter.load_config()
    text = await _ai_text()
    if edit:
        try:
            await target.edit_text(text, reply_markup=admin_ai_kb(cfg.ai_images))
            return
        except Exception:
            pass
    await target.answer(
        text,
        reply_markup=admin_ai_kb(cfg.ai_images),
    )


@router.message(Command("admin"))
@router.message(F.text == BTN_ADMIN)
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(await _admin_home_text(), reply_markup=admin_home_kb())


@router.callback_query(F.data.in_({"a:home", "a:stats"}))
async def admin_home(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.clear()
    await _show_home(callback.message, edit=True)
    await callback.answer()


@router.callback_query(F.data == "a:ai")
async def admin_ai(callback: CallbackQuery) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await _show_ai(callback.message, edit=True)
    await callback.answer()


# ------------------------------------------------------------------------------- key


@router.callback_query(F.data == "a:key")
async def admin_key_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.set_state(AdminFlow.api_key)
    await callback.message.answer(ADMIN_KEY_ASK, reply_markup=cancel_menu())
    await callback.answer()


@router.message(
    StateFilter(AdminFlow.api_key),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def admin_key_save(message: Message, state: FSMContext) -> None:
    key = (message.text or "").strip()
    try:
        await message.delete()
    except Exception:
        pass
    if not key.startswith("sk-or-") or len(key) < 20:
        await message.answer(ADMIN_KEY_INVALID)
        return

    await db.set_setting("openrouter_api_key", key)
    cfg = await openrouter.load_config()
    webstatus.STATUS.ai_ready = cfg.ready
    status = ADMIN_KEY_CHECK_FAIL
    try:
        info = await openrouter.check_key(cfg)
        usage = info.get("usage")
        try:
            usage_value = float(usage)
        except (TypeError, ValueError):
            usage_value = 0.0
        status = ADMIN_KEY_OK.format(usage=usage_value)
    except AIError as exc:
        log.warning("API kalit tekshiruvida xatolik: %s", exc)
        status = ADMIN_KEY_BAD.format(error=esc(str(exc)[:200]))
    except Exception as exc:
        log.exception("API kalitni tekshirishda xatolik")
        status = ADMIN_KEY_BAD.format(error=esc(str(exc)[:200]))

    await state.clear()
    await message.answer(
        ADMIN_KEY_SAVED.format(status=status), reply_markup=main_menu(True)
    )
    await message.answer(await _ai_text(), reply_markup=admin_ai_kb((await openrouter.load_config()).ai_images))


# ----------------------------------------------------------------------------- model


@router.callback_query(F.data == "a:model")
async def admin_model(callback: CallbackQuery) -> None:
    if callback.message is None:
        await callback.answer()
        return
    cfg = await openrouter.load_config()
    try:
        await callback.message.edit_text(
            ADMIN_MODEL.format(model=esc(cfg.text_model)),
            reply_markup=admin_models_kb(),
        )
    except Exception:
        await callback.message.answer(
            ADMIN_MODEL.format(model=esc(cfg.text_model)),
            reply_markup=admin_models_kb(),
        )
    await callback.answer()


async def _set_model(message: Message, model: str) -> None:
    await db.set_setting("text_model", model)
    await db.set_setting("vision_model", model)
    cfg = await openrouter.load_config()
    await message.answer(
        ADMIN_MODEL_SET.format(model=esc(model)), reply_markup=main_menu(True)
    )
    await message.answer(await _ai_text(), reply_markup=admin_ai_kb(cfg.ai_images))


@router.callback_query(F.data.in_({f"a:m:{key}" for key in CUSTOM_MODELS}))
async def admin_model_quick(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    key = (callback.data or "").split(":", 2)[-1]
    model = CUSTOM_MODELS.get(key)
    if not model:
        await callback.answer("Noto'g'ri model", show_alert=True)
        return
    await state.clear()
    await db.set_setting("text_model", model)
    await db.set_setting("vision_model", model)
    await callback.answer("✅ Model o'zgartirildi")
    cfg = await openrouter.load_config()
    try:
        await callback.message.edit_text(
            await _ai_text(), reply_markup=admin_ai_kb(cfg.ai_images)
        )
    except Exception:
        await callback.message.answer(await _ai_text(), reply_markup=admin_ai_kb(cfg.ai_images))


@router.callback_query(F.data == "a:m:custom")
async def admin_model_custom(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.set_state(AdminFlow.text_model)
    await callback.message.answer(ADMIN_MODEL_ASK, reply_markup=cancel_menu())
    await callback.answer()


@router.message(
    StateFilter(AdminFlow.text_model),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def admin_model_save(message: Message, state: FSMContext) -> None:
    model = (message.text or "").strip()
    if "/" not in model or len(model) < 5 or " " in model:
        await message.answer(ADMIN_MODEL_INVALID)
        return
    await state.clear()
    await _set_model(message, model[:120])


# ------------------------------------------------------------------ image model


@router.callback_query(F.data == "a:imgmodel")
async def admin_image_model(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.set_state(AdminFlow.image_model)
    await callback.message.answer(ADMIN_IMAGE_MODEL_ASK, reply_markup=cancel_menu())
    await callback.answer()


@router.message(
    StateFilter(AdminFlow.image_model),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def admin_image_model_save(message: Message, state: FSMContext) -> None:
    model = (message.text or "").strip()
    if "/" not in model or len(model) < 5 or " " in model:
        await message.answer(ADMIN_IMAGE_MODEL_INVALID)
        return
    await db.set_setting("image_model", model[:120])
    await state.clear()
    await message.answer(
        ADMIN_IMAGE_MODEL_SET.format(model=esc(model)), reply_markup=main_menu(True)
    )
    cfg = await openrouter.load_config()
    await message.answer(await _ai_text(), reply_markup=admin_ai_kb(cfg.ai_images))


# ------------------------------------------------------------------------ ai images


@router.callback_query(F.data == "a:img")
async def admin_toggle_images(callback: CallbackQuery) -> None:
    if callback.message is None:
        await callback.answer()
        return
    cfg = await openrouter.load_config()
    new_value = not cfg.ai_images
    await db.set_setting("ai_images_enabled", "1" if new_value else "0")
    await callback.answer("✅ Yoqildi" if new_value else "✅ O'chirildi")
    updated = await openrouter.load_config()
    try:
        await callback.message.edit_text(
            await _ai_text(), reply_markup=admin_ai_kb(updated.ai_images)
        )
    except Exception:
        await callback.message.answer(
            await _ai_text(), reply_markup=admin_ai_kb(updated.ai_images)
        )


# ---------------------------------------------------------------------------- limit


@router.callback_query(F.data == "a:limit")
async def admin_limit(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    limit = await db.get_daily_limit()
    await state.set_state(AdminFlow.daily_limit)
    await callback.message.answer(
        ADMIN_LIMIT_ASK.format(limit=limit), reply_markup=cancel_menu()
    )
    await callback.answer()


@router.message(
    StateFilter(AdminFlow.daily_limit),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def admin_limit_save(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    try:
        limit = int(raw)
    except ValueError:
        await message.answer(ADMIN_LIMIT_INVALID)
        return
    if limit < 1 or limit > 100:
        await message.answer(ADMIN_LIMIT_INVALID)
        return
    await db.set_setting("daily_limit", str(limit))
    await state.clear()
    await message.answer(
        ADMIN_LIMIT_SET.format(limit=limit), reply_markup=main_menu(True)
    )
    cfg = await openrouter.load_config()
    await message.answer(await _ai_text(), reply_markup=admin_ai_kb(cfg.ai_images))


# ------------------------------------------------------------------------ broadcast


@router.callback_query(F.data == "a:bc")
async def admin_broadcast(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.set_state(AdminFlow.broadcast)
    await callback.message.answer(ADMIN_BROADCAST_ASK, reply_markup=cancel_menu())
    await callback.answer()


@router.message(
    StateFilter(AdminFlow.broadcast),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def admin_broadcast_preview(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("Xabar bo'sh. Qayta yozing.")
        return
    await state.update_data(broadcast_text=text)
    await state.set_state(None)
    count = len(await db.all_tg_ids())
    preview = ADMIN_BROADCAST_PREVIEW.format(text=text, count=count)
    try:
        await message.answer(
            preview,
            reply_markup=broadcast_confirm_kb(count),
            disable_web_page_preview=True,
        )
    except TelegramBadRequest:
        # Noto'g'ri HTML bo'lsa, ko'rinishni xavfsiz (escape qilingan) matnda ko'rsatamiz.
        await message.answer(
            ADMIN_BROADCAST_PREVIEW.format(text=esc(text), count=count),
            reply_markup=broadcast_confirm_kb(count),
            disable_web_page_preview=True,
        )


@router.callback_query(F.data == "a:bccancel")
async def admin_broadcast_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if callback.message is not None:
        try:
            await callback.message.edit_text("❌ Xabar yuborilmadi.")
        except Exception:
            pass
        await callback.message.answer("Admin panel", reply_markup=main_menu(True))
    await callback.answer()


@router.callback_query(F.data == "a:bcsend")
async def admin_broadcast_send(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    data = await state.get_data()
    text = str(data.get("broadcast_text") or "").strip()
    if not text:
        await callback.answer("Xabar topilmadi. Qaytadan yuboring.", show_alert=True)
        return
    await callback.answer()
    targets = await db.all_tg_ids()
    total = len(targets)
    ok = 0
    fail = 0
    await callback.message.edit_text(ADMIN_BROADCAST_RUNNING.format(done=0, total=total))

    for index, tg_id in enumerate(targets, start=1):
        try:
            await callback.bot.send_message(tg_id, text, disable_web_page_preview=True)
            ok += 1
        except Exception:
            try:
                await callback.bot.send_message(
                    tg_id, text, parse_mode=None, disable_web_page_preview=True
                )
                ok += 1
            except Exception:
                fail += 1
        if index % 25 == 0:
            try:
                await callback.message.edit_text(
                    ADMIN_BROADCAST_RUNNING.format(done=index, total=total)
                )
            except Exception:
                pass
        await asyncio.sleep(0.04)

    await state.clear()
    try:
        await callback.message.edit_text(ADMIN_BROADCAST_DONE.format(ok=ok, fail=fail))
    except Exception:
        await callback.message.answer(ADMIN_BROADCAST_DONE.format(ok=ok, fail=fail))
    await callback.message.answer("Admin panel", reply_markup=main_menu(True))


# ---------------------------------------------------------------------------- users


@router.callback_query(F.data == "a:users")
async def admin_users(callback: CallbackQuery) -> None:
    if callback.message is None:
        await callback.answer()
        return
    users = await db.recent_users(15)
    lines = []
    for item in users:
        badge = "👑" if item["is_admin"] else "👤"
        username = f"@{item['username']}" if item["username"] else "—"
        lines.append(
            f"{badge} <b>{esc(item['full_name'] or '—')}</b> · {username}\n"
            f"   <code>{item['tg_id']}</code> · 📚 {item['material_count']}"
        )
    text = ADMIN_USERS_TITLE.format(count=len(users), rows="\n\n".join(lines) or "—")
    text += f"\n\n{ADMIN_GRANT_USAGE}"
    try:
        await callback.message.edit_text(text, reply_markup=back_admin_kb())
    except Exception:
        await callback.message.answer(text, reply_markup=back_admin_kb())
    await callback.answer()


# --------------------------------------------------------------------------- grant


@router.message(Command("grant"))
async def cmd_grant(message: Message) -> None:
    await _toggle_admin(message, True)


@router.message(Command("revoke"))
async def cmd_revoke(message: Message) -> None:
    await _toggle_admin(message, False)


async def _toggle_admin(message: Message, value: bool) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await message.answer(ADMIN_GRANT_USAGE)
        return
    tg_id = int(parts[1].strip())
    changed = await db.set_admin(tg_id, value)
    if not changed:
        await message.answer(ADMIN_USER_NOT_FOUND)
        return
    template = ADMIN_GRANTED if value else ADMIN_REVOKED
    await message.answer(template.format(tg_id=tg_id))


__all__ = ["router"]
