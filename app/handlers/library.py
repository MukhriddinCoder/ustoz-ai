from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .. import db
from ..config import settings
from ..keyboards import BTN_LIBRARY, main_menu
from ..services.media import safe_filename
from ..texts import (
    DOCX_CAPTION,
    LIBRARY_EMPTY,
    LIBRARY_TITLE,
    MATERIAL_GONE,
    MATERIAL_NO_ACCESS,
    esc,
    topic_short,
)
log = logging.getLogger(__name__)
router = Router(name="library")

PAGE_SIZE = 8


def _material_path(relative: str) -> Path:
    return settings.base_dir / relative


async def _render_library(
    target: Message,
    tg_id: int,
    is_admin: bool,
    page: int,
    *,
    edit: bool,
) -> None:
    total = await db.count_materials(tg_id)
    if total == 0:
        text = LIBRARY_EMPTY
        markup = None
    else:
        pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        page = max(0, min(page, pages - 1))
        materials = await db.list_materials(tg_id, limit=PAGE_SIZE, offset=page * PAGE_SIZE)
        rows: list[list[InlineKeyboardButton]] = []
        for index, material in enumerate(materials, start=page * PAGE_SIZE + 1):
            label = (
                f"{index}. {material['grade']}-sinf · "
                f"{topic_short(str(material['topic']), 30)}"
            )
            rows.append(
                [InlineKeyboardButton(text=label, callback_data=f"m:{material['id']}")]
            )
        navigation: list[InlineKeyboardButton] = []
        if page > 0:
            navigation.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"ml:{page - 1}"))
        if page < pages - 1:
            navigation.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"ml:{page + 1}"))
        if navigation:
            rows.append(navigation)
        text = LIBRARY_TITLE.format(total=total)
        if pages > 1:
            text += f"\n\n📄 Sahifa: {page + 1}/{pages}"
        markup = InlineKeyboardMarkup(inline_keyboard=rows)

    if edit:
        try:
            await target.edit_text(text, reply_markup=markup)
            return
        except Exception:
            pass
    await target.answer(text, reply_markup=markup if markup else main_menu(is_admin))


@router.message(Command("library"))
@router.message(F.text == BTN_LIBRARY)
async def cmd_library(
    message: Message, state: FSMContext, user: Any, is_admin: bool
) -> None:
    await state.clear()
    await _render_library(message, int(user["tg_id"]), is_admin, 0, edit=False)


@router.callback_query(F.data.startswith("ml:"))
async def library_page(
    callback: CallbackQuery, state: FSMContext, user: Any, is_admin: bool
) -> None:
    if callback.message is None:
        await callback.answer()
        return
    try:
        page = int((callback.data or "").split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer()
        return
    await _render_library(
        callback.message, int(user["tg_id"]), is_admin, page, edit=True
    )
    await callback.answer()


@router.callback_query(F.data.startswith("m:"))
async def send_material(
    callback: CallbackQuery, state: FSMContext, user: Any, is_admin: bool
) -> None:
    if callback.message is None:
        await callback.answer()
        return
    try:
        material_id = int((callback.data or "").split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer()
        return

    material = await db.get_material(material_id)
    if material is None:
        await callback.answer(MATERIAL_GONE, show_alert=True)
        return
    if int(material["tg_id"]) != int(user["tg_id"]) and not is_admin:
        await callback.answer(MATERIAL_NO_ACCESS, show_alert=True)
        return

    pptx_path = _material_path(str(material["pptx_path"] or ""))
    docx_path = _material_path(str(material["docx_path"] or ""))
    if not pptx_path.exists() and not docx_path.exists():
        await callback.answer(MATERIAL_GONE, show_alert=True)
        return

    await callback.answer()
    base = safe_filename(
        f"{material['grade']}-sinf {material['topic']}",
        fallback="dars",
    )
    if pptx_path.exists():
        try:
            await callback.message.answer_document(
                FSInputFile(pptx_path, filename=f"{base}.pptx"),
                caption=(
                    f"🎞 <b>{esc(material['topic'])}</b>\n"
                    f"🎓 {material['grade']}-sinf · {esc(material['subject'])}\n"
                    f"📊 {material['slides']} ta slayd"
                ),
            )
        except Exception:
            log.exception("PPTX faylni qayta yuborishda xatolik")
    if docx_path.exists():
        try:
            await callback.message.answer_document(
                FSInputFile(docx_path, filename=f"{base}_dars_ishlanmasi.docx"),
                caption=DOCX_CAPTION.format(topic=esc(topic_short(str(material["topic"]), 150))),
            )
        except Exception:
            log.exception("DOCX faylni qayta yuborishda xatolik")
