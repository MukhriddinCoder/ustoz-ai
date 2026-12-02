from __future__ import annotations

import logging
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db
from ..keyboards import (
    BTN_SETTINGS,
    BTN_SKIP,
    MENU_TEXTS,
    cancel_menu,
    main_menu,
    settings_kb,
    settings_lang_kb,
    skip_menu,
)
from ..states import SettingsFlow
from ..texts import (
    SETTINGS_ASK_NAME,
    SETTINGS_ASK_SCHOOL,
    SETTINGS_LANGUAGE,
    SETTINGS_SAVED,
    SETTINGS_TEXT,
    esc,
    lang_label,
)

log = logging.getLogger(__name__)
router = Router(name="settings")


def _settings_text(user: Any) -> str:
    return SETTINGS_TEXT.format(
        name=esc(user["full_name"] or "—"),
        school=esc(user["school"] or "—"),
        language=lang_label(str(user["language"] or "uz")),
        tg_id=user["tg_id"],
    )


async def _show_settings(target: Message, user: Any, is_admin: bool) -> None:
    await target.answer(_settings_text(user), reply_markup=settings_kb())


@router.message(Command("settings"))
@router.message(F.text == BTN_SETTINGS)
async def cmd_settings(
    message: Message, state: FSMContext, user: Any, is_admin: bool
) -> None:
    await state.clear()
    await _show_settings(message, user, is_admin)


@router.callback_query(F.data == "st:home")
async def settings_home(callback: CallbackQuery, user: Any) -> None:
    if callback.message is None:
        await callback.answer()
        return
    refreshed = await db.get_user(int(user["tg_id"])) or user
    try:
        await callback.message.edit_text(
            _settings_text(refreshed), reply_markup=settings_kb()
        )
    except Exception:
        await callback.message.answer(_settings_text(refreshed), reply_markup=settings_kb())
    await callback.answer()


@router.callback_query(F.data == "st:name")
async def settings_name(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.set_state(SettingsFlow.name)
    await callback.message.answer(SETTINGS_ASK_NAME, reply_markup=cancel_menu())
    await callback.answer()


@router.callback_query(F.data == "st:school")
async def settings_school(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.set_state(SettingsFlow.school)
    await callback.message.answer(
        SETTINGS_ASK_SCHOOL.format(skip=BTN_SKIP), reply_markup=skip_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "st:lang")
async def settings_language(callback: CallbackQuery, user: Any) -> None:
    if callback.message is None:
        await callback.answer()
        return
    try:
        await callback.message.edit_text(
            SETTINGS_LANGUAGE,
            reply_markup=settings_lang_kb(str(user["language"] or "uz")),
        )
    except Exception:
        await callback.message.answer(
            SETTINGS_LANGUAGE,
            reply_markup=settings_lang_kb(str(user["language"] or "uz")),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("st:lang:"))
async def settings_set_language(
    callback: CallbackQuery, user: Any, is_admin: bool
) -> None:
    code = (callback.data or "").split(":", 2)[-1]
    if code not in {"uz", "ru", "en"}:
        await callback.answer("Noto'g'ri til", show_alert=True)
        return
    await db.update_user(int(user["tg_id"]), language=code)
    if callback.message is not None:
        refreshed = await db.get_user(int(user["tg_id"])) or user
        try:
            await callback.message.edit_text(
                _settings_text(refreshed), reply_markup=settings_kb()
            )
        except Exception:
            await callback.message.answer(
                _settings_text(refreshed), reply_markup=settings_kb()
            )
    await callback.answer(f"✅ {lang_label(code)}")


@router.message(
    StateFilter(SettingsFlow.name),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def save_name(message: Message, state: FSMContext, user: Any, is_admin: bool) -> None:
    name = " ".join((message.text or "").split())
    if len(name) < 3:
        await message.answer("Ism juda qisqa. Kamida 3 ta belgi kiriting.")
        return
    await db.update_user(int(user["tg_id"]), full_name=name[:80])
    await state.clear()
    refreshed = await db.get_user(int(user["tg_id"])) or user
    await message.answer(SETTINGS_SAVED, reply_markup=main_menu(is_admin))
    await _show_settings(message, refreshed, is_admin)


@router.message(StateFilter(SettingsFlow.school), F.text == BTN_SKIP)
async def skip_school(message: Message, state: FSMContext, user: Any, is_admin: bool) -> None:
    await db.update_user(int(user["tg_id"]), school="")
    await state.clear()
    refreshed = await db.get_user(int(user["tg_id"])) or user
    await message.answer(SETTINGS_SAVED, reply_markup=main_menu(is_admin))
    await _show_settings(message, refreshed, is_admin)


@router.message(
    StateFilter(SettingsFlow.school),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def save_school(message: Message, state: FSMContext, user: Any, is_admin: bool) -> None:
    school = " ".join((message.text or "").split())
    if len(school) < 2:
        await message.answer("Maktab nomi juda qisqa. Qayta yozing yoki /cancel bosing.")
        return
    await db.update_user(int(user["tg_id"]), school=school[:150])
    await state.clear()
    refreshed = await db.get_user(int(user["tg_id"])) or user
    await message.answer(SETTINGS_SAVED, reply_markup=main_menu(is_admin))
    await _show_settings(message, refreshed, is_admin)
