from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from .texts import grade_text, lang_label

BTN_NEW = "🚀 Yangi dars materiali"
BTN_LIBRARY = "📚 Mening materiallarim"
BTN_SETTINGS = "⚙️ Sozlamalar"
BTN_HELP = "ℹ️ Yordam"
BTN_ADMIN = "🛠 Admin panel"
BTN_CANCEL = "❌ Bekor qilish"
BTN_SKIP = "⏭ O'tkazib yuborish"

# Reply-keyboard matnlari. Matn kutilayotgan FSM qadamlarida bu tugmalar
# oddiy matn sifatida qabul qilinmasligi kerak.
MENU_TEXTS = frozenset(
    {
        BTN_NEW,
        BTN_LIBRARY,
        BTN_SETTINGS,
        BTN_HELP,
        BTN_ADMIN,
        BTN_CANCEL,
        BTN_SKIP,
    }
)

GRADES = (5, 6, 7, 8, 9, 10, 11)
SLIDE_OPTIONS = (8, 10, 12, 14, 16)
SUBJECTS = (
    "Matematika",
    "Fizika",
    "Kimyo",
    "Biologiya",
    "Geografiya",
    "Tarix",
    "Ona tili va adabiyot",
    "Ingliz tili",
    "Rus tili",
    "Informatika",
    "Iqtisod",
)


def _button(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=data)


def main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows: list[list[KeyboardButton]] = [
        [KeyboardButton(text=BTN_NEW)],
        [KeyboardButton(text=BTN_LIBRARY), KeyboardButton(text=BTN_SETTINGS)],
        [KeyboardButton(text=BTN_HELP)],
    ]
    if is_admin:
        rows.append([KeyboardButton(text=BTN_ADMIN)])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        input_field_placeholder="Mavzu yoki buyruqni yozing...",
    )


def cancel_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
    )


def skip_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_SKIP)], [KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
    )


def grades_kb() -> InlineKeyboardMarkup:
    buttons = [_button(grade_text(grade), f"g:{grade}") for grade in GRADES]
    rows = [buttons[index : index + 4] for index in range(0, len(buttons), 4)]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def subjects_kb() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for index in range(0, len(SUBJECTS), 2):
        row = [_button(SUBJECTS[index], f"s:{index}")]
        if index + 1 < len(SUBJECTS):
            row.append(_button(SUBJECTS[index + 1], f"s:{index + 1}"))
        rows.append(row)
    rows.append([_button("✍️ Boshqa fan", "s:c")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def slides_kb() -> InlineKeyboardMarkup:
    buttons = [_button(f"{count} ta", f"n:{count}") for count in SLIDE_OPTIONS]
    return InlineKeyboardMarkup(
        inline_keyboard=[buttons[:3], buttons[3:]]
    )


def language_kb(default: str = "uz") -> InlineKeyboardMarkup:
    labels = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Ruscha", "en": "🇬🇧 Inglizcha"}
    buttons = []
    for code, label in labels.items():
        mark = "✅ " if code == default else ""
        buttons.append(_button(f"{mark}{label}", f"l:{code}"))
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


def images_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button("✅ Rasmlar yetarli", "i:done")],
            [
                _button("➡️ Rasmsiz davom etish", "i:skip"),
                _button("🗑 Tozalash", "i:clear"),
            ],
        ]
    )


def ocr_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button("✅ Ha, davom etamiz", "o:ok")],
            [_button("✏️ Mavzuni o'zim yozaman", "o:edit")],
        ]
    )


def confirm_kb(ai_available: bool, ai_on: bool) -> InlineKeyboardMarkup:
    rows = [[_button("🚀 Yaratish", "c:start")]]
    if ai_available:
        status = "yoqilgan" if ai_on else "o'chirilgan"
        rows.append([_button(f"🤖 AI rasmlar: {status}", "c:ai")])
    rows.append(
        [
            _button("🖼 Rasmlarni o'zgartirish", "c:images"),
            _button("🔄 Boshidan", "c:restart"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def retry_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button("🔁 Qayta urinish", "c:start")],
            [_button("🔄 Boshidan boshlash", "c:restart")],
        ]
    )


def settings_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button("👤 Ismni o'zgartirish", "st:name")],
            [_button("🏫 Maktabni o'zgartirish", "st:school")],
            [_button("🌐 Standart til", "st:lang")],
        ]
    )


def settings_lang_kb(current: str) -> InlineKeyboardMarkup:
    rows = []
    for code in ("uz", "ru", "en"):
        mark = "✅ " if code == current else ""
        rows.append([_button(f"{mark}{lang_label(code)}", f"st:lang:{code}")])
    rows.append([_button("⬅️ Orqaga", "st:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_home_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _button("📊 Statistika", "a:stats"),
                _button("🔑 AI sozlamalari", "a:ai"),
            ],
            [
                _button("📢 Xabar yuborish", "a:bc"),
                _button("👥 Foydalanuvchilar", "a:users"),
            ],
            [_button("🔄 Yangilash", "a:home")],
        ]
    )


def admin_ai_kb(images_on: bool) -> InlineKeyboardMarkup:
    toggle = "🔴 O'chirish" if images_on else "🟢 Yoqish"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button("🔑 API kalitni almashtirish", "a:key")],
            [_button("🧠 Modelni almashtirish", "a:model")],
            [
                _button(f"🤖 AI rasmlar: {toggle}", "a:img"),
                _button("📊 Limit", "a:limit"),
            ],
            [_button("🎨 Rasm modeli", "a:imgmodel")],
            [_button("⬅️ Admin panel", "a:home")],
        ]
    )


def admin_models_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button("⚡ Gemini 3.5 Flash (tavsiya)", "a:m:flash")],
            [_button("💸 Gemini 3.1 Flash Lite", "a:m:lite")],
            [_button("🧠 Gemini 3.1 Pro", "a:m:pro")],
            [_button("✍️ Boshqa model ID", "a:m:custom")],
            [_button("⬅️ Orqaga", "a:ai")],
        ]
    )


def broadcast_confirm_kb(count: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(f"📤 {count} ta foydalanuvchiga yuborish", "a:bcsend")],
            [_button("❌ Bekor qilish", "a:bccancel")],
        ]
    )


def back_admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[_button("⬅️ Admin panel", "a:home")]]
    )
