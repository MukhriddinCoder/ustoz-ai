from __future__ import annotations

import html
from datetime import datetime

BRAND = "Ustoz AI"

# ------------------------------------------------------------------ onboarding / menu

WELCOME_NEW = (
    "👋 <b>Assalomu alaykum!</b>\n\n"
    "Men <b>Ustoz AI</b> — o'qituvchilar uchun aqlli yordamchiman. "
    "Mavzuni yozing yoki darslik sahifasini rasmga oling — men bir necha daqiqada "
    "tayyor <b>prezentatsiya</b> va <b>dars ishlanmasi</b> yaratib beraman.\n\n"
    "📚 5–11-sinflar uchun barcha fanlar\n"
    "🖼 Yuborgan rasmlaringiz slaydlarga joylanadi\n"
    "📝 45 daqiqalik dars uchun to'liq reja\n\n"
    "Avval ism-familiyangizni kiriting (u prezentatsiyada ko'rinadi):"
)

WELCOME_BACK = (
    "👋 <b>Xush kelibsiz, {name}!</b>\n\n"
    "Nima yaratamiz? <b>Yangi dars materiali</b> tugmasini bosing yoki mavzuni yozing."
)

ASK_NAME = (
    "👤 <b>Ism va familiyangizni kiriting.</b>\n\n"
    "Masalan: <i>Aziza Karimova</i>\n"
    "Bu ma'lumot prezentatsiya va dars ishlanmasida ko'rsatiladi."
)

ASK_NAME_AGAIN = "Ism-familiya juda qisqa. Iltimos, to'liqroq yozing (kamida 3 ta belgi)."

ASK_SCHOOL = (
    "🏫 <b>Maktabingiz nomini kiriting.</b>\n\n"
    "Masalan: <i>14-son umumta'lim maktabi</i>\n"
    "Maktab nomi hujjatlarga chiroyli joylashtiriladi."
)

SCHOOL_SKIP = "⏭ O'tkazib yuborish"
CANCEL = "❌ Bekor qilish"

ONBOARD_DONE = (
    "✅ <b>Rahmat, {name}!</b>\n\n"
    "Endi dars materiallarini yaratishni boshlashimiz mumkin.\n"
    "Asosiy menyudan <b>«Yangi dars materiali»</b>ni tanlang."
)

ONBOARD_ADMIN_NOTE = (
    "\n\n🛠 Siz bot administratorisiz. Admin panel orqali API kalit, model "
    "va foydalanuvchilarni boshqarishingiz mumkin."
)

MAIN_MENU_TITLE = "🏠 <b>Asosiy menyu</b>\n\nKerakli bo'limni tanlang:"

HELP_TEXT = (
    "ℹ️ <b>Qanday ishlaydi?</b>\n\n"
    "<b>1.</b> «Yangi dars materiali» → sinf va fanni tanlang.\n"
    "<b>2.</b> Mavzuni yozing <i>yoki</i> darslik sahifasini rasmga oling — "
    "AI matnni o'qib oladi.\n"
    "<b>3.</b> Slaydlar soni va tilni tanlang.\n"
    "<b>4.</b> Xohishingizga ko'ra rasm yuboring — ular slaydlarga chiroyli joylanadi.\n"
    "<b>5.</b> «Yaratish» tugmasini bosing.\n\n"
    "Natijada sizga <b>2 ta fayl</b> keladi:\n"
    "🎞 <b>PPTX prezentatsiya</b> — muqova, maqsadlar, nazariya, amaliy mashq, "
    "savol-javob, xulosa va uyga vazifa bilan.\n"
    "📝 <b>DOCX dars ishlanmasi</b> — 45 daqiqalik to'liq reja, texnologik xarita, "
    "baholash mezonlari va reflektsiya bilan.\n\n"
    "💡 <b>Maslahatlar:</b>\n"
    "• Mavzuni aniq yozing: «Fotosintez jarayoni», «Kvadrat tenglamalar».\n"
    "• Rasm sifatli va tiniq bo'lsin.\n"
    "• Bitta dars uchun 8–12 ta slayd yetarli.\n\n"
    "📌 <b>Buyruqlar:</b>\n"
    "/new — yangi material\n"
    "/library — saqlangan materiallar\n"
    "/settings — profil sozlamalari\n"
    "/id — Telegram ID ingiz\n"
    "/cancel — amalni bekor qilish"
)

NO_ACCESS = "⛔️ Bu bo'lim faqat administrator uchun."

# ------------------------------------------------------------------------ new lesson

ASK_GRADE = (
    "🎓 <b>Qaysi sinf uchun dars tayyorlaymiz?</b>\n\n"
    "5 dan 11 gacha sinfni tanlang:"
)

ASK_SUBJECT = "📘 <b>{grade}-sinf</b>\n\nQaysi fan bo'yicha dars tayyorlaymiz?"

ASK_CUSTOM_SUBJECT = (
    "✍️ <b>Fan nomini yozing.</b>\n\n"
    "Masalan: <i>Astronomiya</i>, <i>Iqtisod asoslari</i> yoki <i>Chizmachilik</i>."
)

ASK_TOPIC = (
    "📖 <b>Dars mavzusini yozing</b> yoki <b>darslik sahifasini rasmga oling</b>.\n\n"
    "Masalan: <i>Fotosintez jarayoni</i>, <i>Kvadrat tenglamalar</i>, "
    "<i>Alisher Navoiy hayoti va ijodi</i>.\n\n"
    "🖼 Mavzuni rasm sifatida yuborsangiz, uni o'qib, asosiy fikrlarni ajratib olaman."
)

TOPIC_TOO_SHORT = "Mavzu juda qisqa. Iltimos, mavzuni to'liqroq yozing."
TOPIC_TOO_LONG = "Mavzu juda uzun. Iltimos, 300 belgidan oshirmang."

OCR_PROGRESS = "🔎 <b>Rasm o'qilmoqda...</b>\n\nMavzu va asosiy fikrlarni ajratib olyapman."
OCR_FAILED = (
    "😕 <b>Rasmdan mavzuni aniq o'qib ololmadim.</b>\n\n"
    "Mavzuni matn ko'rinishida yozing yoki tiniqroq rasm yuboring."
)
OCR_EMPTY = (
    "Rasmda dars mavzusi topilmadi. Mavzuni matn ko'rinishida yozing."
)
OCR_RESULT = (
    "🔎 <b>Rasmdan aniqlandi</b>\n\n"
    "📖 <b>Mavzu:</b> {topic}\n"
    "{extra}"
    "{points}"
    "\n\nShu mavzu asosida davom etamizmi?"
)

ASK_SLIDES = (
    "🎞 <b>Nechta asosiy slayd bo'lsin?</b>\n\n"
    "Muqova va yakuniy slayd bundan tashqari qo'shiladi. "
    "8–12 ta slayd 45 daqiqalik dars uchun eng mos."
)

ASK_LANGUAGE = "🌐 <b>Material qaysi tilda bo'lsin?</b>"

ASK_IMAGES = (
    "🖼 <b>Rasmlar qo'shamizmi?</b>\n\n"
    "Darsga oid rasm, chizma, sxema yoki darslik sahifasini yuboring "
    "(maksimum <b>{max_images} ta</b>). Men ularni slaydlarga chiroyli joylashtiraman.\n\n"
    "Rasmlarni yuborib bo'lgach <b>«Rasmlar yetarli»</b> tugmasini bosing. "
    "Rasmsiz ham davom etishingiz mumkin."
)

IMAGES_ADDED = "🖼 <b>{count}/{max_images}</b> ta rasm qabul qilindi."
IMAGES_LIMIT = (
    "🖼 <b>{max_images} ta rasm yetarli.</b>\n\n"
    "Qolgan rasmlar keyingi materialga ishlatiladi. Davom etamiz."
)
IMAGES_NOT_IMAGE = "Bu fayl rasm emas. JPG yoki PNG formatdagi rasm yuboring."
IMAGES_CLEARED = "🗑 Rasmlar tozalandi."
IMAGES_EMPTY = "Hali rasm yubormadingiz."

CONFIRM_READY = (
    "✅ <b>Hammasi tayyor!</b>\n\n"
    "🎓 Sinf: <b>{grade}</b>\n"
    "📘 Fan: <b>{subject}</b>\n"
    "📖 Mavzu: <b>{topic}</b>\n"
    "🎞 Slaydlar: <b>{slides} ta</b> (+ muqova va yakun)\n"
    "🌐 Til: <b>{language}</b>\n"
    "🖼 Rasmlar: <b>{images} ta</b>\n"
    "🤖 AI illyustratsiya: <b>{ai_status}</b>\n"
    "📅 Sana: {date}\n\n"
    "🚀 <b>«Yaratish»</b> tugmasini bosing. Tayyorlanish odatda 1–3 daqiqa oladi."
)

AI_ON = "yoqilgan"
AI_OFF = "o'chirilgan"

GENERATING_AI = (
    "⏳ <b>Material tayyorlanmoqda...</b>\n\n"
    "1/3 · Dars mazmuni AI yordamida yozilmoqda. Bu 30–90 soniya olishi mumkin."
)
GENERATING_IMAGES = (
    "🎨 <b>Illyustratsiyalar yaratilmoqda...</b>\n\n"
    "2/3 · Slaydlar uchun rasmlar tayyorlanmoqda ({current}/{total})."
)
GENERATING_FILES = (
    "🧩 <b>Fayllar yig'ilmoqda...</b>\n\n"
    "3/3 · Prezentatsiya va dars ishlanmasi chiroyli formatlanmoqda."
)
GENERATION_DONE = (
    "✅ <b>Tayyor!</b>\n\n"
    "Quyida 2 ta fayl yuborildi:\n"
    "🎞 Prezentatsiya (.pptx)\n"
    "📝 Dars ishlanmasi (.docx)\n\n"
    "Fayllarni ochib, maktabingiz uslubiga moslab tahrirlashingiz mumkin."
)
AFTER_GENERATION = (
    "Yana bir dars tayyorlaymizmi? <b>«Yangi dars materiali»</b> tugmasini bosing.\n"
    "Oldingi ishlaringiz <b>«Mening materiallarim»</b> bo'limida saqlanadi."
)
PPTX_CAPTION = (
    "🎞 <b>{title}</b>\n"
    "🎓 {grade}-sinf · {subject}\n"
    "📊 {slides} ta slayd · 🖼 {images} ta rasm"
)
DOCX_CAPTION = (
    "📝 <b>Dars ishlanmasi</b>\n"
    "📖 {topic}\n\n"
    "45 daqiqalik to'liq reja: maqsadlar, texnologik xarita, savollar, "
    "baholash va uyga vazifa."
)

LIMIT_REACHED = (
    "⏳ <b>Kunlik limit tugadi.</b>\n\n"
    "Bugun <b>{limit} ta</b> material yaratdingiz. Ertaga yana davom etishingiz mumkin.\n"
    "Cheklovni administrator oshiradi."
)
LIMIT_INFO = "📊 Bugungi limitingiz: <b>{used}/{limit}</b>"

NOT_CONFIGURED = (
    "⚙️ <b>AI hali sozlanmagan.</b>\n\n"
    "Administrator OpenRouter API kalitini kiritishi kerak. "
    "Agar siz administrator bo'lsangiz: <b>Admin panel → OpenRouter sozlamalari</b>."
)

GENERIC_ERROR = (
    "😕 <b>Kutilmagan xatolik yuz berdi.</b>\n\n"
    "Iltimos, birozdan keyin qayta urinib ko'ring. Muammo takrorlansa, administratorga xabar bering."
)
RETRY_HINT = "\n\nQayta urinish uchun «Yaratish» tugmasini bosing."

AI_ERRORS = {
    "no_key": NOT_CONFIGURED,
    "auth": (
        "🔐 <b>OpenRouter API kaliti qabul qilinmadi.</b>\n\n"
        "Administrator kalitni yangilashi kerak: <b>Admin panel → OpenRouter sozlamalari</b>."
    ),
    "credits": (
        "💳 <b>OpenRouter balansida mablag' yetarli emas.</b>\n\n"
        "Administrator hisobni to'ldirishi yoki boshqa model tanlashi kerak."
    ),
    "rate_limit": (
        "⏳ <b>AI serveri band.</b>\n\n"
        "Bir necha soniyadan keyin qayta urinib ko'ring."
    ),
    "timeout": (
        "⌛️ <b>AI javobi juda kechikdi.</b>\n\n"
        "Mavzuni biroz soddalashtirib qayta urinib ko'ring."
    ),
    "network": (
        "🌐 <b>AI serveriga ulanishda muammo.</b>\n\n"
        "Internet aloqasini tekshirib, qayta urinib ko'ring."
    ),
    "bad_json": (
        "🤖 <b>AI javobini qayta ishlashda xatolik.</b>\n\n"
        "Qayta urinib ko'ring — odatda ikkinchi urinishda ishlaydi."
    ),
    "model": (
        "⚙️ <b>Tanlangan AI model mavjud emas yoki qo'llab-quvvatlanmaydi.</b>\n\n"
        "Administrator admin panelda modelni almashtirishi kerak."
    ),
    "api": (
        "🤖 <b>AI xizmatida xatolik yuz berdi.</b>\n\n"
        "Birozdan keyin qayta urinib ko'ring."
    ),
    "content": (
        "📄 <b>AI to'liq dars mazmunini yarata olmadi.</b>\n\n"
        "Mavzuni aniqlashtirib, qayta urinib ko'ring."
    ),
}


def ai_error_text(code: str) -> str:
    return AI_ERRORS.get(code, GENERIC_ERROR)


# --------------------------------------------------------------------------- library

LIBRARY_EMPTY = (
    "📭 <b>Hali materiallaringiz yo'q.</b>\n\n"
    "<b>«Yangi dars materiali»</b> tugmasini bosib, birinchi darsni yarating."
)
LIBRARY_TITLE = "📚 <b>Mening materiallarim</b>\n\nJami: <b>{total} ta</b>. Kerakli materialni tanlang:"
LIBRARY_PAGE_EMPTY = "Bu sahifada material yo'q."
MATERIAL_GONE = "😕 Fayl topilmadi. U o'chirilgan yoki ko'chirilgan bo'lishi mumkin."
MATERIAL_NO_ACCESS = "⛔️ Bu material sizga tegishli emas."

# -------------------------------------------------------------------------- settings

SETTINGS_TEXT = (
    "⚙️ <b>Profil sozlamalari</b>\n\n"
    "👤 Ism: <b>{name}</b>\n"
    "🏫 Maktab: <b>{school}</b>\n"
    "🌐 Standart til: <b>{language}</b>\n\n"
    "Hisob: <b>{tg_id}</b>"
)
SETTINGS_ASK_NAME = "👤 Yangi ism-familiyani kiriting:"
SETTINGS_ASK_SCHOOL = (
    "🏫 Yangi maktab nomini kiriting:\n\n<i>Bo'sh qoldirish uchun «{skip}» tugmasini bosing.</i>"
)
SETTINGS_SAVED = "✅ Saqlandi!"
SETTINGS_LANGUAGE = "🌐 Standart tilni tanlang:"

# ----------------------------------------------------------------------------- admin

ADMIN_TITLE = "🛠 <b>Admin panel</b>"
ADMIN_STATS = (
    "📊 <b>Statistika</b>\n\n"
    "👥 Foydalanuvchilar: <b>{users}</b> (onboarding: {onboarded})\n"
    "🛠 Adminlar: <b>{admins}</b>\n"
    "📚 Materiallar: <b>{materials}</b>\n"
    "📅 Bugun: <b>{today}</b> · 7 kun: <b>{week}</b>\n\n"
    "🏆 <b>Top fanlar:</b>\n{top}\n\n"
    "🤖 Model: <code>{model}</code>\n"
    "🔑 API kalit: {key_status}"
)
ADMIN_AI = (
    "🔑 <b>OpenRouter sozlamalari</b>\n\n"
    "Kalit: <code>{key}</code>\n"
    "Matn modeli: <code>{text_model}</code>\n"
    "Rasm modeli: <code>{image_model}</code>\n"
    "🤖 AI illyustratsiyalar: <b>{images_status}</b>\n"
    "📊 Kunlik limit: <b>{limit} ta</b>\n\n"
    "Kalit, model, rasm modeli va limitni shu yerdan o'zgartirishingiz mumkin."
)
ADMIN_KEY_ASK = (
    "🔑 <b>OpenRouter API kalitini yuboring.</b>\n\n"
    "Kalit <code>sk-or-</code> bilan boshlanadi. Uni https://openrouter.ai/keys "
    "sahifasidan olasiz.\n\n"
    "⚠️ Xavfsizlik uchun yuborilgan xabar avtomatik o'chiriladi. "
    "Bekor qilish: /cancel"
)
ADMIN_KEY_SAVED = (
    "✅ <b>Kalit saqlandi.</b>\n\n{status}\n\nEndi test darsini yaratib ko'ring."
)
ADMIN_KEY_INVALID = (
    "⚠️ <b>Kalit formati noto'g'ri.</b>\n\n"
    "OpenRouter kalitlari <code>sk-or-</code> bilan boshlanadi. Qayta yuboring."
)
ADMIN_KEY_BAD = "⚠️ Kalit saqlandi, lekin tekshiruvda xatolik: <b>{error}</b>"
ADMIN_KEY_OK = "🔑 Kalit ishlaydi. Foydalanilgan: <b>${usage:.4f}</b>"
ADMIN_KEY_CHECK_FAIL = "🔑 Kalitni tekshirib bo'lmadi (API javob bermadi)."
ADMIN_MODEL = (
    "🧠 <b>AI modelini tanlang</b>\n\n"
    "Hozirgi model: <code>{model}</code>\n\n"
    "⚡ <b>Gemini 3.5 Flash</b> — sifat va tezlik balansi (tavsiya etiladi).\n"
    "💸 <b>Gemini 3.1 Flash Lite</b> — eng arzon, oddiy mavzular uchun.\n"
    "🧠 <b>Gemini 3.1 Pro</b> — eng yuqori sifat, qimmatroq.\n\n"
    "Model barcha yangi materiallarga qo'llanadi."
)
ADMIN_MODEL_SET = "✅ Model o'zgartirildi: <code>{model}</code>"
ADMIN_MODEL_ASK = (
    "✍️ <b>Model ID sini yuboring.</b>\n\n"
    "Masalan: <code>google/gemini-3.5-flash</code>\n"
    "OpenRouter'dagi istalgan multimodal model ID si ishlaydi."
)
ADMIN_MODEL_INVALID = "Model ID noto'g'ri. U <code>provider/model</code> ko'rinishida bo'lishi kerak."
ADMIN_IMAGE_MODEL_ASK = (
    "🎨 <b>Rasm modeli ID sini yuboring.</b>\n\n"
    "Masalan: <code>google/gemini-3.1-flash-image</code>\n\n"
    "Bu model faqat AI illyustratsiyalar yoqilganda ishlatiladi."
)
ADMIN_IMAGE_MODEL_SET = "✅ Rasm modeli o'zgartirildi: <code>{model}</code>"
ADMIN_IMAGE_MODEL_INVALID = (
    "Rasm modeli ID noto'g'ri. U <code>provider/model</code> ko'rinishida bo'lishi kerak."
)
ADMIN_LIMIT_ASK = (
    "📊 <b>Kunlik limitni kiriting.</b>\n\n"
    "1 dan 100 gacha butun son. Hozirgi limit: <b>{limit}</b>.\n"
    "Adminlar uchun limit qo'llanmaydi."
)
ADMIN_LIMIT_INVALID = "1–100 oralig'ida butun son kiriting."
ADMIN_LIMIT_SET = "✅ Kunlik limit: <b>{limit} ta</b>"
ADMIN_IMAGES_TOGGLE = "✅ AI illyustratsiyalar endi: <b>{status}</b>"
ADMIN_BROADCAST_ASK = (
    "📢 <b>Barcha foydalanuvchilarga xabar</b>\n\n"
    "Yubormoqchi bo'lgan xabaringizni yozing. Formatlash (HTML) ishlaydi.\n"
    "Bekor qilish: /cancel"
)
ADMIN_BROADCAST_PREVIEW = (
    "📢 <b>Xabar ko'rinishi:</b>\n\n{text}\n\n"
    "👥 Qabul qiluvchilar: <b>{count} ta</b>\n\n"
    "Yuborishni tasdiqlaysizmi?"
)
ADMIN_BROADCAST_RUNNING = "📤 Yuborilmoqda... <b>{done}/{total}</b>"
ADMIN_BROADCAST_DONE = (
    "✅ <b>Xabar yuborildi</b>\n\n"
    "Muvaffaqiyatli: <b>{ok}</b>\nXatolik: <b>{fail}</b>"
)
ADMIN_USERS_TITLE = "👥 <b>Foydalanuvchilar</b> (oxirgi {count} ta)\n\n{rows}"
ADMIN_GRANT_USAGE = "Foydalanish: <code>/grant 123456789</code>"
ADMIN_GRANTED = "✅ <b>{tg_id}</b> admin qilindi."
ADMIN_REVOKED = "✅ <b>{tg_id}</b> adminlikdan olindi."
ADMIN_USER_NOT_FOUND = "Bunday foydalanuvchi topilmadi (u botga /start bosmagan)."
ADMIN_ACCESS_ONLY = "⛔️ Bu amal faqat admin uchun."
ADMIN_AI_IMAGES_ON = "yoqilgan"
ADMIN_AI_IMAGES_OFF = "o'chirilgan"

# ------------------------------------------------------------------- languages/labels

LANGUAGE_LABELS = {"uz": "O'zbekcha", "ru": "Ruscha", "en": "Inglizcha"}
LANGUAGE_NAMES = {
    "uz": "o'zbek tilida (lotin yozuvida)",
    "ru": "rus tilida",
    "en": "ingliz tilida",
}
LOCALE_NAMES = {"uz": "o'zbek (lotin)", "ru": "rus", "en": "ingliz"}
GRADE_WORD = {"uz": "sinf", "ru": "класс", "en": "grade"}

SLIDE_LABELS = {
    "uz": {
        "subject": "Fan",
        "grade": "Sinf",
        "teacher": "O'qituvchi",
        "date": "Sana",
        "objectives": "Dars maqsadlari",
        "educational": "Ta'limiy",
        "developing": "Rivojlantiruvchi",
        "upbringing": "Tarbiyaviy",
        "terms": "Asosiy tushunchalar",
        "quiz": "Savol-javob",
        "question": "Savol",
        "answer": "Javob",
        "homework": "Uyga vazifa",
        "thanks": "Rahmat!",
        "reflection": "Refleksiya",
        "summary": "Xulosa",
        "activity": "Amaliy mashg'ulot",
        "page": "Slayd",
        "prepared_by": "Tayyorladi",
        "prepared_with": "Ustoz AI bilan tayyorlandi",
        "minutes": "daqiqa",
        "key_points": "Asosiy fikrlar",
        "lesson": "Dars",
        "source": "Manba",
    },
    "ru": {
        "subject": "Предмет",
        "grade": "Класс",
        "teacher": "Учитель",
        "date": "Дата",
        "objectives": "Цели урока",
        "educational": "Образовательная",
        "developing": "Развивающая",
        "upbringing": "Воспитательная",
        "terms": "Ключевые понятия",
        "quiz": "Вопрос-ответ",
        "question": "Вопрос",
        "answer": "Ответ",
        "homework": "Домашнее задание",
        "thanks": "Спасибо!",
        "reflection": "Рефлексия",
        "summary": "Итог",
        "activity": "Практическая работа",
        "page": "Слайд",
        "prepared_by": "Подготовил(а)",
        "prepared_with": "Создано с Ustoz AI",
        "minutes": "мин",
        "key_points": "Ключевые идеи",
        "lesson": "Урок",
        "source": "Источник",
    },
    "en": {
        "subject": "Subject",
        "grade": "Grade",
        "teacher": "Teacher",
        "date": "Date",
        "objectives": "Lesson objectives",
        "educational": "Educational",
        "developing": "Developmental",
        "upbringing": "Upbringing",
        "terms": "Key concepts",
        "quiz": "Quiz",
        "question": "Question",
        "answer": "Answer",
        "homework": "Homework",
        "thanks": "Thank you!",
        "reflection": "Reflection",
        "summary": "Summary",
        "activity": "Activity",
        "page": "Slide",
        "prepared_by": "Prepared by",
        "prepared_with": "Made with Ustoz AI",
        "minutes": "min",
        "key_points": "Key points",
        "lesson": "Lesson",
        "source": "Source",
    },
}

DOC_LABELS = {
    "uz": {
        "doc_title": "DARS ISHLANMASI",
        "school": "Maktab",
        "date": "Sana",
        "teacher": "O'qituvchi",
        "grade": "Sinf",
        "subject": "Fan",
        "topic": "Mavzu",
        "duration": "Dars davomiyligi",
        "minutes": "daqiqa",
        "objectives": "Darsning maqsadlari",
        "educational": "Ta'limiy maqsad",
        "developing": "Rivojlantiruvchi maqsad",
        "upbringing": "Tarbiyaviy maqsad",
        "general": "Dars haqida umumiy ma'lumot",
        "lesson_type": "Dars turi",
        "methods": "Qo'llaniladigan metodlar",
        "equipment": "Dars jihozi",
        "process": "Darsning texnologik xaritasi",
        "stage": "Bosqich",
        "time": "Vaqt",
        "teacher_activity": "O'qituvchi faoliyati",
        "student_activity": "O'quvchi faoliyati",
        "method": "Metod",
        "terms": "Asosiy tushunchalar",
        "term": "Tushuncha",
        "definition": "Izoh",
        "questions": "Mustahkamlash savollari",
        "answer": "Javob",
        "homework": "Uyga vazifa",
        "assessment": "Baholash mezonlari",
        "reflection": "Refleksiya",
        "signature": "O'qituvchi imzosi",
        "generated_by": "Ustoz AI yordamida tayyorlandi",
    },
    "ru": {
        "doc_title": "ПЛАН УРОКА",
        "school": "Школа",
        "date": "Дата",
        "teacher": "Учитель",
        "grade": "Класс",
        "subject": "Предмет",
        "topic": "Тема",
        "duration": "Продолжительность урока",
        "minutes": "минут",
        "objectives": "Цели урока",
        "educational": "Образовательная цель",
        "developing": "Развивающая цель",
        "upbringing": "Воспитательная цель",
        "general": "Общая информация об уроке",
        "lesson_type": "Тип урока",
        "methods": "Методы обучения",
        "equipment": "Оборудование",
        "process": "Технологическая карта урока",
        "stage": "Этап",
        "time": "Время",
        "teacher_activity": "Деятельность учителя",
        "student_activity": "Деятельность учеников",
        "method": "Метод",
        "terms": "Ключевые понятия",
        "term": "Понятие",
        "definition": "Определение",
        "questions": "Вопросы для закрепления",
        "answer": "Ответ",
        "homework": "Домашнее задание",
        "assessment": "Критерии оценивания",
        "reflection": "Рефлексия",
        "signature": "Подпись учителя",
        "generated_by": "Подготовлено с помощью Ustoz AI",
    },
    "en": {
        "doc_title": "LESSON PLAN",
        "school": "School",
        "date": "Date",
        "teacher": "Teacher",
        "grade": "Grade",
        "subject": "Subject",
        "topic": "Topic",
        "duration": "Lesson duration",
        "minutes": "minutes",
        "objectives": "Lesson objectives",
        "educational": "Educational objective",
        "developing": "Developmental objective",
        "upbringing": "Upbringing objective",
        "general": "General lesson information",
        "lesson_type": "Lesson type",
        "methods": "Teaching methods",
        "equipment": "Equipment",
        "process": "Lesson process map",
        "stage": "Stage",
        "time": "Time",
        "teacher_activity": "Teacher activity",
        "student_activity": "Student activity",
        "method": "Method",
        "terms": "Key concepts",
        "term": "Concept",
        "definition": "Definition",
        "questions": "Review questions",
        "answer": "Answer",
        "homework": "Homework",
        "assessment": "Assessment criteria",
        "reflection": "Reflection",
        "signature": "Teacher signature",
        "generated_by": "Prepared with Ustoz AI",
    },
}

DEFAULT_STAGES = {
    "uz": [
        ("Tashkiliy qism", "3 daqiqa"),
        ("O'tilgan mavzuni takrorlash", "5 daqiqa"),
        ("Motivatsiya va mavzuga kirish", "5 daqiqa"),
        ("Yangi mavzuni tushuntirish", "15 daqiqa"),
        ("Mustahkamlash va amaliy mashg'ulot", "10 daqiqa"),
        ("Baholash", "4 daqiqa"),
        ("Uyga vazifa va reflektsiya", "3 daqiqa"),
    ],
    "ru": [
        ("Организационный момент", "3 минуты"),
        ("Повторение пройденного", "5 минут"),
        ("Мотивация и введение в тему", "5 минут"),
        ("Объяснение новой темы", "15 минут"),
        ("Закрепление и практика", "10 минут"),
        ("Оценивание", "4 минуты"),
        ("Домашнее задание и рефлексия", "3 минуты"),
    ],
    "en": [
        ("Organizational moment", "3 minutes"),
        ("Review of prior knowledge", "5 minutes"),
        ("Motivation and introduction", "5 minutes"),
        ("Explanation of new material", "15 minutes"),
        ("Practice and consolidation", "10 minutes"),
        ("Assessment", "4 minutes"),
        ("Homework and reflection", "3 minutes"),
    ],
}

FALLBACK_OBJECTIVES = {
    "uz": {
        "educational": [
            "Mavzuning asosiy tushunchalarini o'zlashtirish",
            "Olingan bilimlarni amaliy vaziyatlarda qo'llash",
        ],
        "developing": [
            "Mantiqiy va tanqidiy fikrlashni rivojlantirish",
            "Mustaqil ishlash ko'nikmalarini shakllantirish",
        ],
        "upbringing": [
            "Atrof-muhitga mas'uliyatli munosabatni tarbiyalash",
            "Jamoada ishlash madaniyatini shakllantirish",
        ],
    },
    "ru": {
        "educational": [
            "Освоить основные понятия темы",
            "Применять знания в практических ситуациях",
        ],
        "developing": [
            "Развивать логическое и критическое мышление",
            "Формировать навыки самостоятельной работы",
        ],
        "upbringing": [
            "Воспитывать ответственное отношение к окружающему миру",
            "Формировать культуру работы в команде",
        ],
    },
    "en": {
        "educational": [
            "Master the key concepts of the topic",
            "Apply knowledge in practical situations",
        ],
        "developing": [
            "Develop logical and critical thinking",
            "Build independent learning skills",
        ],
        "upbringing": [
            "Encourage responsible attitudes to the environment",
            "Build a culture of teamwork",
        ],
    },
}


def get_slide_labels(language: str) -> dict[str, str]:
    return SLIDE_LABELS.get(language, SLIDE_LABELS["uz"])


def get_doc_labels(language: str) -> dict[str, str]:
    return DOC_LABELS.get(language, DOC_LABELS["uz"])


def get_default_stages(language: str) -> list[tuple[str, str]]:
    return DEFAULT_STAGES.get(language, DEFAULT_STAGES["uz"])


def get_fallback_objectives(language: str) -> dict[str, list[str]]:
    return FALLBACK_OBJECTIVES.get(language, FALLBACK_OBJECTIVES["uz"])


def lang_label(language: str) -> str:
    return LANGUAGE_LABELS.get(language, LANGUAGE_LABELS["uz"])


def grade_text(grade: int, language: str = "uz") -> str:
    return f"{grade}-{GRADE_WORD.get(language, 'sinf')}"


def date_text() -> str:
    return datetime.now().strftime("%d.%m.%Y")


def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=False)


def truncate(value: str, limit: int, suffix: str = "…") -> str:
    value = (value or "").strip()
    if len(value) <= limit:
        return value
    return value[: max(0, limit - 1)].rstrip() + suffix


def topic_short(topic: str, limit: int = 42) -> str:
    return truncate(topic, limit)
