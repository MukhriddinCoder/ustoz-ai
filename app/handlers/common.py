from __future__ import annotations

from typing import Any

from aiogram import F, Router
from aiogram.filters import BaseFilter, Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from .. import db
from ..flow_utils import discard_flow_files
from ..keyboards import (
    BTN_ADMIN,
    BTN_CANCEL,
    BTN_HELP,
    BTN_LIBRARY,
    BTN_NEW,
    BTN_SETTINGS,
    BTN_SKIP,
    MENU_TEXTS,
    cancel_menu,
    main_menu,
    skip_menu,
)
from ..states import NewLesson, Onboarding
from ..texts import (
    ASK_NAME,
    ASK_NAME_AGAIN,
    ASK_SCHOOL,
    HELP_TEXT,
    MAIN_MENU_TITLE,
    NO_ACCESS,
    ONBOARD_ADMIN_NOTE,
    ONBOARD_DONE,
    WELCOME_BACK,
    WELCOME_NEW,
    esc,
)

router = Router(name="common")


def _display_name(user: Any) -> str:
    name = str(user["full_name"] or "").strip()
    if name:
        return name.split()[0]
    return "ustoz"


async def _finish_onboarding(message: Message, state: FSMContext, user: Any, is_admin: bool) -> None:
    await db.update_user(int(user["tg_id"]), onboarded=1)
    await state.clear()
    text = ONBOARD_DONE.format(name=esc(_display_name(user)))
    if is_admin:
        text += ONBOARD_ADMIN_NOTE
    await message.answer(text, reply_markup=main_menu(is_admin))


@router.message(CommandStart())
async def cmd_start(
    message: Message, state: FSMContext, user: Any, is_admin: bool
) -> None:
    await state.clear()
    if not user["onboarded"]:
        await state.set_state(Onboarding.name)
        await message.answer(WELCOME_NEW, reply_markup=cancel_menu())
        return
    await message.answer(
        WELCOME_BACK.format(name=esc(_display_name(user))),
        reply_markup=main_menu(is_admin),
    )


@router.message(
    Onboarding.name,
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def onboarding_name(message: Message, state: FSMContext, user: Any) -> None:
    name = (message.text or "").strip()
    name = " ".join(name.split())
    if len(name) < 3:
        await message.answer(ASK_NAME_AGAIN)
        return
    if len(name) > 80:
        name = name[:80]
    await db.update_user(int(user["tg_id"]), full_name=name)
    await state.update_data(full_name=name)
    await state.set_state(Onboarding.school)
    await message.answer(ASK_SCHOOL, reply_markup=skip_menu())


@router.message(Onboarding.name, F.text == BTN_SKIP)
async def onboarding_name_skip(message: Message) -> None:
    await message.answer(
        "Ism-familiyani kiritish majburiy. Yoki bekor qilib, keyinroq /start orqali qayta boshlang."
    )


@router.message(Onboarding.school, F.text == BTN_SKIP)
async def onboarding_school_skip(
    message: Message, state: FSMContext, user: Any, is_admin: bool
) -> None:
    await db.update_user(int(user["tg_id"]), school="")
    refreshed = await db.get_user(int(user["tg_id"]))
    await _finish_onboarding(message, state, refreshed or user, is_admin)


@router.message(
    Onboarding.school,
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def onboarding_school(
    message: Message, state: FSMContext, user: Any, is_admin: bool
) -> None:
    school = " ".join((message.text or "").split())
    if len(school) > 150:
        school = school[:150]
    if len(school) < 2:
        await message.answer("Maktab nomi juda qisqa. Qayta yozing yoki o'tkazib yuboring.")
        return
    await db.update_user(int(user["tg_id"]), school=school)
    refreshed = await db.get_user(int(user["tg_id"]))
    await _finish_onboarding(message, state, refreshed or user, is_admin)


@router.message(
    StateFilter(Onboarding.name, Onboarding.school),
    F.text.in_({BTN_NEW, BTN_LIBRARY, BTN_SETTINGS, BTN_HELP, BTN_ADMIN}),
)
async def onboarding_menu_guard(message: Message) -> None:
    await message.answer(
        "Avval ro'yxatdan o'tishni yakunlang.\n\n"
        "Ism-familiyani kiriting yoki bekor qilish uchun «❌ Bekor qilish» tugmasini bosing."
    )


@router.message(Command("cancel"))
@router.message(F.text == BTN_CANCEL)
async def cmd_cancel(message: Message, state: FSMContext, is_admin: bool) -> None:
    if await state.get_state() == NewLesson.generating.state:
        await message.answer(
            "⏳ <b>Material hali tayyorlanmoqda.</b>\n\n"
            "Iltimos, fayllar yuborilguncha kuting — bekor qilish mumkin emas."
        )
        return
    await discard_flow_files(state)
    await state.clear()
    await message.answer(
        "❌ Amal bekor qilindi.\n\n" + MAIN_MENU_TITLE,
        reply_markup=main_menu(is_admin),
    )


@router.message(Command("help"))
@router.message(F.text == BTN_HELP)
async def cmd_help(message: Message, is_admin: bool) -> None:
    await message.answer(HELP_TEXT, reply_markup=main_menu(is_admin))


@router.message(Command("id"))
async def cmd_id(message: Message) -> None:
    user = message.from_user
    if user is None:
        return
    username = f"@{user.username}" if user.username else "—"
    await message.answer(
        f"🆔 <b>Sizning Telegram ID:</b> <code>{user.id}</code>\n"
        f"👤 Username: {esc(username)}"
    )


@router.message(F.text == BTN_ADMIN)
@router.message(Command("admin"))
async def admin_button_guard(message: Message, is_admin: bool) -> None:
    # Admin router birinchi ro'yxatga olinadi; bu yerga faqat admin bo'lmagan
    # foydalanuvchilar tushadi.
    if is_admin:
        await message.answer("Admin panel: /admin", reply_markup=main_menu(True))
        return
    await message.answer(NO_ACCESS, reply_markup=main_menu(False))


class _NotOnboarded(BaseFilter):
    async def __call__(self, event: Message) -> bool:
        user = event.from_user
        if user is None:
            return False
        row = await db.get_user(user.id)
        if row is None:
            # Yangi foydalanuvchi hali bazaga yozilmagan bo'ladi.
            return True
        return not int(row["onboarded"])


@router.message(_NotOnboarded())
async def onboarding_gate(message: Message, state: FSMContext) -> None:
    """Ro'yxatdan o'tmagan foydalanuvchini boshqa amallarga qo'ymaydi."""
    if await state.get_state() == Onboarding.school.state:
        await message.answer(ASK_SCHOOL, reply_markup=skip_menu())
        return
    await state.set_state(Onboarding.name)
    await message.answer(WELCOME_NEW, reply_markup=cancel_menu())
