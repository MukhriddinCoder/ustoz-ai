from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any
from uuid import uuid4

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message, ReactionTypeEmoji

from .. import db
from ..config import settings
from ..flow_utils import discard_flow_files
from ..keyboards import (
    BTN_NEW,
    GRADES,
    MENU_TEXTS,
    SLIDE_OPTIONS,
    SUBJECTS,
    confirm_kb,
    grades_kb,
    images_kb,
    language_kb,
    main_menu,
    ocr_kb,
    retry_kb,
    slides_kb,
    subjects_kb,
)
from ..services import generator, media, openrouter
from ..services.openrouter import AIError
from ..states import NewLesson
from ..texts import (
    AI_OFF,
    AI_ON,
    ASK_CUSTOM_SUBJECT,
    ASK_GRADE,
    ASK_IMAGES,
    ASK_LANGUAGE,
    ASK_SLIDES,
    ASK_SUBJECT,
    ASK_TOPIC,
    CONFIRM_READY,
    DOCX_CAPTION,
    GENERATION_DONE,
    GENERIC_ERROR,
    IMAGES_CLEARED,
    IMAGES_EMPTY,
    IMAGES_LIMIT,
    IMAGES_NOT_IMAGE,
    LIMIT_REACHED,
    OCR_EMPTY,
    OCR_FAILED,
    OCR_PROGRESS,
    OCR_RESULT,
    PPTX_CAPTION,
    TOPIC_TOO_LONG,
    TOPIC_TOO_SHORT,
    AFTER_GENERATION,
    ai_error_text,
    date_text,
    esc,
    lang_label,
    topic_short,
)

log = logging.getLogger(__name__)
router = Router(name="create")

_active_users: set[int] = set()
_image_locks: dict[int, asyncio.Lock] = {}


def _lock_for(tg_id: int) -> asyncio.Lock:
    lock = _image_locks.get(tg_id)
    if lock is None:
        lock = asyncio.Lock()
        _image_locks[tg_id] = lock
    return lock


async def _safe_edit(message: Message, text: str, reply_markup=None) -> bool:
    try:
        await message.edit_text(text, reply_markup=reply_markup)
        return True
    except TelegramBadRequest as exc:
        detail = str(exc).lower()
        if "message is not modified" in detail:
            return True
        log.debug("Xabarni tahrirlab bo'lmadi: %s", exc)
        try:
            await message.answer(text, reply_markup=reply_markup)
            return True
        except Exception:
            log.exception("Yangi holat xabarini yuborib bo'lmadi")
            return False


async def _begin(target: Message, state: FSMContext, user: Any, *, edit: bool = False) -> None:
    tg_id = int(user["tg_id"])
    if tg_id in _active_users:
        await target.answer(
            "⏳ <b>Avvalgi material hali tayyorlanmoqda.</b>\n\n"
            "Tugagach yangi darsni boshlashingiz mumkin."
        )
        return
    await discard_flow_files(state)
    await state.clear()
    await state.set_state(NewLesson.grade)
    if edit:
        await _safe_edit(target, ASK_GRADE, grades_kb())
    else:
        await target.answer(ASK_GRADE, reply_markup=grades_kb())


@router.message(Command("new"))
@router.message(F.text == BTN_NEW)
async def cmd_new(message: Message, state: FSMContext, user: Any) -> None:
    await _begin(message, state, user)


# ------------------------------------------------------------------- quick start


@router.message(
    StateFilter(None),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def quick_topic(message: Message, state: FSMContext) -> None:
    """Asosiy menyudan to'g'ridan-to'g'ri yozilgan mavzu."""
    topic = " ".join((message.text or "").split())
    if len(topic) < 3:
        await message.answer(TOPIC_TOO_SHORT)
        return
    if len(topic) > 300:
        await message.answer(TOPIC_TOO_LONG)
        return
    await state.clear()
    await state.update_data(topic=topic, source_text="")
    await _after_topic(message, state, edit=False)


@router.message(StateFilter(None), F.photo)
@router.message(StateFilter(None), F.document)
async def quick_photo(message: Message, state: FSMContext) -> None:
    """Asosiy menyudan yuborilgan darslik sahifasi rasmi."""
    await state.clear()
    await state.set_state(NewLesson.topic)
    await topic_photo(message, state)


# ------------------------------------------------------------------------ grade/subject


@router.callback_query(StateFilter(NewLesson.grade), F.data.startswith("g:"))
async def choose_grade(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    try:
        grade = int((callback.data or "").split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("Noto'g'ri tanlov", show_alert=True)
        return
    if grade not in GRADES:
        await callback.answer("Noto'g'ri sinf", show_alert=True)
        return
    await state.update_data(grade=grade)
    await state.set_state(NewLesson.subject)
    await _safe_edit(callback.message, ASK_SUBJECT.format(grade=grade), subjects_kb())
    await callback.answer()


@router.callback_query(StateFilter(NewLesson.subject), F.data.startswith("s:"))
async def choose_subject(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    value = (callback.data or "").split(":", 1)[1]
    if value == "c":
        await state.set_state(NewLesson.custom_subject)
        await _safe_edit(callback.message, ASK_CUSTOM_SUBJECT)
        await callback.answer()
        return
    try:
        index = int(value)
        subject = SUBJECTS[index]
    except (ValueError, IndexError):
        await callback.answer("Noto'g'ri fan", show_alert=True)
        return
    await state.update_data(subject=subject)
    await _after_subject(callback.message, state, edit=True)
    await callback.answer()


@router.message(
    StateFilter(NewLesson.custom_subject),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def custom_subject(message: Message, state: FSMContext) -> None:
    subject = " ".join((message.text or "").split())
    if len(subject) < 2:
        await message.answer("Fan nomi juda qisqa. Qayta yozing.")
        return
    if len(subject) > 80:
        subject = subject[:80]
    await state.update_data(subject=subject)
    await _after_subject(message, state, edit=False)


# ------------------------------------------------------------------------------- topic


async def _ask_slides(target: Message, state: FSMContext, *, edit: bool) -> None:
    await state.set_state(NewLesson.slides)
    if edit:
        await _safe_edit(target, ASK_SLIDES, slides_kb())
    else:
        await target.answer(ASK_SLIDES, reply_markup=slides_kb())


async def _ask_grade(target: Message, state: FSMContext, *, edit: bool) -> None:
    data = await state.get_data()
    topic = str(data.get("topic") or "")
    prefix = ""
    if topic:
        prefix = f"📖 <b>Mavzu:</b> {esc(topic_short(topic, 160))}\n\n"
    await state.set_state(NewLesson.grade)
    if edit:
        await _safe_edit(target, prefix + ASK_GRADE, grades_kb())
    else:
        await target.answer(prefix + ASK_GRADE, reply_markup=grades_kb())


async def _after_subject(target: Message, state: FSMContext, *, edit: bool) -> None:
    data = await state.get_data()
    if data.get("topic"):
        await _ask_slides(target, state, edit=edit)
        return
    await state.set_state(NewLesson.topic)
    if edit:
        await _safe_edit(target, ASK_TOPIC)
    else:
        await target.answer(ASK_TOPIC)


async def _after_topic(target: Message, state: FSMContext, *, edit: bool) -> None:
    data = await state.get_data()
    if not data.get("grade") or not data.get("subject"):
        await _ask_grade(target, state, edit=edit)
        return
    await _ask_slides(target, state, edit=edit)


@router.message(
    StateFilter(NewLesson.topic),
    F.text,
    ~F.text.startswith("/"),
    ~F.text.in_(MENU_TEXTS),
)
async def topic_text(message: Message, state: FSMContext) -> None:
    topic = " ".join((message.text or "").split())
    if len(topic) < 3:
        await message.answer(TOPIC_TOO_SHORT)
        return
    if len(topic) > 300:
        await message.answer(TOPIC_TOO_LONG)
        return
    await state.update_data(topic=topic, source_text="")
    await _after_topic(message, state, edit=False)


async def _download_incoming(message: Message, destination: Path) -> bool:
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        if message.photo:
            await message.bot.download(message.photo[-1], destination=destination)
            return True
        if message.document:
            await message.bot.download(message.document, destination=destination)
            return True
    except Exception:
        log.exception("Rasmni yuklab olishda xatolik")
    return False


@router.message(StateFilter(NewLesson.topic), F.photo)
@router.message(StateFilter(NewLesson.topic), F.document)
async def topic_photo(message: Message, state: FSMContext) -> None:
    if message.document and not media.mime_is_image(message.document.mime_type):
        await message.answer(IMAGES_NOT_IMAGE)
        return

    status = await message.answer(OCR_PROGRESS)
    raw_path = settings.tmp_dir / str(message.from_user.id) / f"ocr_{uuid4().hex}.jpg"
    normalized = raw_path.with_name(f"ocr_norm_{uuid4().hex}.jpg")
    caption = (message.caption or "").strip()

    try:
        if not await _download_incoming(message, raw_path):
            await status.edit_text(OCR_FAILED)
            return
        await asyncio.to_thread(media.normalize_image, raw_path, normalized)
        image_bytes, mime_type = await asyncio.to_thread(media.vision_bytes, normalized)

        cfg = await openrouter.load_config()
        if not cfg.ready:
            await status.edit_text(ai_error_text("no_key"))
            return

        info = await openrouter.extract_topic(
            image_bytes=image_bytes, mime_type=mime_type, caption=caption
        )
        topic = " ".join(str(info.get("topic") or "").split())
        if not topic:
            topic = caption
        if not topic:
            await status.edit_text(OCR_EMPTY)
            return

        source_text = str(info.get("text") or info.get("summary") or "").strip()
        await state.update_data(
            topic=topic[:300],
            source_text=source_text[:7000],
            ocr_subject=str(info.get("subject") or "").strip(),
            ocr_grade=info.get("grade"),
            ocr_key_points=[str(item) for item in (info.get("key_points") or [])][:4],
        )
        await state.set_state(NewLesson.ocr_confirm)

        extra_parts = []
        if info.get("subject"):
            extra_parts.append(f"📘 {esc(info.get('subject'))}")
        if info.get("grade"):
            extra_parts.append(f"🎓 {esc(info.get('grade'))}-sinf")
        extra = ("\n" + "  ·  ".join(extra_parts) + "\n") if extra_parts else ""

        points = [str(item).strip() for item in (info.get("key_points") or []) if str(item).strip()][:3]
        points_text = ""
        if points:
            points_text = "\n\n🔑 <b>Asosiy fikrlar:</b>\n" + "\n".join(
                f"• {esc(item)}" for item in points
            )

        await status.edit_text(
            OCR_RESULT.format(
                topic=esc(topic_short(topic, 180)),
                extra=extra,
                points=points_text,
            ),
            reply_markup=ocr_kb(),
        )
    except AIError as exc:
        log.warning("OCR xatosi: %s", exc)
        if caption:
            await state.update_data(topic=caption[:300], source_text="")
            await _after_topic(status, state, edit=True)
        else:
            await _safe_edit(status, ai_error_text(exc.code) + "\n\n" + OCR_FAILED)
    except Exception:
        log.exception("Mavzu rasmini qayta ishlashda xatolik")
        await _safe_edit(status, OCR_FAILED)
    finally:
        raw_path.unlink(missing_ok=True)
        normalized.unlink(missing_ok=True)


@router.callback_query(StateFilter(NewLesson.ocr_confirm), F.data == "o:ok")
async def ocr_ok(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await _after_topic(callback.message, state, edit=True)
    await callback.answer()


@router.callback_query(StateFilter(NewLesson.ocr_confirm), F.data == "o:edit")
async def ocr_edit(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.update_data(topic="", source_text="")
    await state.set_state(NewLesson.topic)
    await _safe_edit(callback.message, ASK_TOPIC)
    await callback.answer()


# ------------------------------------------------------------------- slides/language


@router.callback_query(StateFilter(NewLesson.slides), F.data.startswith("n:"))
async def choose_slides(callback: CallbackQuery, state: FSMContext, user: Any) -> None:
    if callback.message is None:
        await callback.answer()
        return
    try:
        count = int((callback.data or "").split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("Noto'g'ri tanlov", show_alert=True)
        return
    if count not in SLIDE_OPTIONS:
        await callback.answer("Noto'g'ri tanlov", show_alert=True)
        return
    await state.update_data(slides=int(count))
    await state.set_state(NewLesson.language)
    default = str(user["language"] or "uz")
    await _safe_edit(callback.message, ASK_LANGUAGE, language_kb(default))
    await callback.answer()


@router.callback_query(StateFilter(NewLesson.language), F.data.startswith("l:"))
async def choose_language(callback: CallbackQuery, state: FSMContext, user: Any) -> None:
    if callback.message is None:
        await callback.answer()
        return
    code = (callback.data or "").split(":", 1)[1]
    if code not in {"uz", "ru", "en"}:
        await callback.answer("Noto'g'ri til", show_alert=True)
        return

    job_id = uuid4().hex[:10]
    job_dir = settings.tmp_dir / str(user["tg_id"]) / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    cfg = await openrouter.load_config()
    await state.update_data(
        language=code,
        images=[],
        job_dir=str(job_dir),
        ai_images=bool(cfg.ai_images),
    )
    await state.set_state(NewLesson.images)
    await _safe_edit(
        callback.message,
        ASK_IMAGES.format(max_images=settings.max_images),
        images_kb(),
    )
    await callback.answer()


# ------------------------------------------------------------------------------ images


@router.message(StateFilter(NewLesson.images), F.photo)
@router.message(StateFilter(NewLesson.images), F.document)
async def add_image(message: Message, state: FSMContext, user: Any) -> None:
    if message.document and not media.mime_is_image(message.document.mime_type):
        await message.answer(IMAGES_NOT_IMAGE)
        return

    tg_id = int(user["tg_id"])
    async with _lock_for(tg_id):
        data = await state.get_data()
        if await state.get_state() != NewLesson.images.state:
            await message.answer("Bu qadam allaqachon yakunlangan. /new orqali yangi dars boshlang.")
            return
        images = list(data.get("images") or [])
        if len(images) >= settings.max_images:
            await message.answer(IMAGES_LIMIT.format(max_images=settings.max_images))
            return
        job_dir_raw = data.get("job_dir")
        if not job_dir_raw:
            await message.answer("Rasmlar papkasi topilmadi. /new orqali qayta boshlang.")
            return
        job_dir = Path(job_dir_raw)
        job_dir.mkdir(parents=True, exist_ok=True)

        raw_path = job_dir / f"raw_{uuid4().hex}.jpg"
        if not await _download_incoming(message, raw_path):
            await message.answer("Rasmni yuklab olib bo'lmadi. Qayta yuboring.")
            return

        try:
            index = len(images) + 1
            destination = job_dir / f"img_{index}_{uuid4().hex[:6]}.jpg"
            await asyncio.to_thread(media.normalize_image, raw_path, destination)
        except Exception:
            log.exception("Rasmni qayta ishlashda xatolik")
            raw_path.unlink(missing_ok=True)
            await message.answer(IMAGES_NOT_IMAGE)
            return
        finally:
            raw_path.unlink(missing_ok=True)

        images.append(str(destination))
        await state.update_data(images=images)
        try:
            await message.react([ReactionTypeEmoji(emoji="👍")])
        except Exception:
            pass

        if len(images) >= settings.max_images:
            await message.answer(IMAGES_LIMIT.format(max_images=settings.max_images))
            await _show_confirm(message, state, user, edit=False)


@router.callback_query(StateFilter(NewLesson.images), F.data == "i:clear")
async def clear_images(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    for item in data.get("images") or []:
        try:
            Path(item).unlink(missing_ok=True)
        except OSError:
            pass
    await state.update_data(images=[])
    await callback.answer(IMAGES_CLEARED)


@router.callback_query(StateFilter(NewLesson.images), F.data.in_({"i:done", "i:skip"}))
async def images_done(callback: CallbackQuery, state: FSMContext, user: Any) -> None:
    if callback.message is None:
        await callback.answer()
        return
    data = await state.get_data()
    if callback.data == "i:skip":
        for item in data.get("images") or []:
            try:
                Path(item).unlink(missing_ok=True)
            except OSError:
                pass
        await state.update_data(images=[])
    await _show_confirm(callback.message, state, user, edit=True)
    await callback.answer()


# ----------------------------------------------------------------------------- confirm


async def _show_confirm(
    target: Message, state: FSMContext, user: Any, *, edit: bool
) -> None:
    data = await state.get_data()
    topic = str(data.get("topic") or "")
    if not topic:
        await target.answer("Mavzu topilmadi. /new orqali qayta boshlang.")
        return

    cfg = await openrouter.load_config()
    ai_available = bool(cfg.ready and cfg.ai_images and cfg.image_model)
    ai_on = bool(data.get("ai_images")) and ai_available
    await state.update_data(ai_images=ai_on)
    await state.set_state(NewLesson.confirm)

    text = CONFIRM_READY.format(
        grade=int(data.get("grade") or 7),
        subject=esc(data.get("subject") or ""),
        topic=esc(topic_short(topic, 160)),
        slides=int(data.get("slides") or 10),
        language=lang_label(str(data.get("language") or "uz")),
        images=len(data.get("images") or []),
        ai_status=AI_ON if ai_on else AI_OFF,
        date=date_text(),
    )
    markup = confirm_kb(ai_available, ai_on)
    if edit:
        if not await _safe_edit(target, text, markup):
            await target.answer(text, reply_markup=markup)
    else:
        await target.answer(text, reply_markup=markup)


@router.callback_query(StateFilter(NewLesson.confirm), F.data == "c:ai")
async def toggle_ai_images(callback: CallbackQuery, state: FSMContext, user: Any) -> None:
    if callback.message is None:
        await callback.answer()
        return
    cfg = await openrouter.load_config()
    if not (cfg.ready and cfg.ai_images and cfg.image_model):
        await callback.answer("AI rasmlar hozir mavjud emas", show_alert=True)
        return
    data = await state.get_data()
    value = not bool(data.get("ai_images"))
    await state.update_data(ai_images=value)
    await _show_confirm(callback.message, state, user, edit=True)
    await callback.answer("Yoqildi" if value else "O'chirildi")


@router.callback_query(StateFilter(NewLesson.confirm), F.data == "c:images")
async def back_to_images(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await state.set_state(NewLesson.images)
    await _safe_edit(
        callback.message,
        ASK_IMAGES.format(max_images=settings.max_images),
        images_kb(),
    )
    await callback.answer()


@router.callback_query(StateFilter(NewLesson.confirm), F.data == "c:restart")
async def restart_flow(callback: CallbackQuery, state: FSMContext, user: Any) -> None:
    if callback.message is None:
        await callback.answer()
        return
    await _begin(callback.message, state, user, edit=True)
    await callback.answer()


# -------------------------------------------------------------------------- generation


def _relative(path: Path) -> str:
    try:
        return path.relative_to(settings.base_dir).as_posix()
    except ValueError:
        return path.as_posix()


async def _send_result(status: Message, is_admin: bool, result: generator.KitResult) -> None:
    content = result.content
    try:
        await status.answer_document(
            FSInputFile(result.pptx_path, filename=f"{result.display_base}.pptx"),
            caption=PPTX_CAPTION.format(
                title=esc(content.get("lesson_title")),
                grade=content.get("grade"),
                subject=esc(content.get("subject")),
                slides=result.total_slides,
                images=result.images_used + result.ai_images_used,
            ),
        )
        await status.answer_document(
            FSInputFile(
                result.docx_path,
                filename=f"{result.display_base}_dars_ishlanmasi.docx",
            ),
            caption=DOCX_CAPTION.format(topic=esc(topic_short(content.get("topic", ""), 150))),
        )
    except Exception:
        log.exception("Tayyor fayllarni yuborishda xatolik")
        await status.answer(
            "⚠️ <b>Fayllar tayyor, lekin ularni yuborishda xatolik yuz berdi.</b>\n\n"
            "Ularni <b>«Mening materiallarim»</b> bo'limidan qayta yuklab olishingiz mumkin."
        )
    await status.answer(AFTER_GENERATION, reply_markup=main_menu(is_admin))


@router.callback_query(StateFilter(NewLesson.confirm), F.data == "c:start")
async def generate_material(
    callback: CallbackQuery, state: FSMContext, user: Any, is_admin: bool
) -> None:
    if callback.message is None:
        await callback.answer()
        return
    tg_id = int(user["tg_id"])
    if tg_id in _active_users:
        await callback.answer("⏳ Avvalgi material hali tayyorlanmoqda", show_alert=True)
        return

    # Qo'sh tugmani bosishdan himoya: har qanday qaytishda tozalanadi.
    _active_users.add(tg_id)
    status = callback.message
    try:
        data = await state.get_data()
        required = ("grade", "subject", "topic", "language", "slides")
        if any(not data.get(key) for key in required):
            await callback.answer(
                "Ma'lumotlar to'liq emas. /new orqali qayta boshlang.",
                show_alert=True,
            )
            return

        limit = await db.get_daily_limit()
        used = await db.usage_today(int(user["id"]))
        if not is_admin and used >= limit:
            await callback.answer()
            await _safe_edit(
                status,
                LIMIT_REACHED.format(limit=limit),
                reply_markup=main_menu(is_admin),
            )
            return

        await callback.answer()
        await state.set_state(NewLesson.generating)
        await _safe_edit(
            status,
            "⏳ <b>Material tayyorlanmoqda...</b>\n\n"
            "1/3 · Dars mazmuni AI yordamida yozilmoqda. Bu 30–90 soniya olishi mumkin.",
        )

        job_dir_raw = data.get("job_dir")
        job_dir = (
            Path(job_dir_raw)
            if job_dir_raw
            else settings.tmp_dir / str(tg_id) / uuid4().hex[:10]
        )
        job_dir.mkdir(parents=True, exist_ok=True)
        images = [Path(item) for item in data.get("images") or [] if Path(item).exists()]

        async def progress(text: str) -> None:
            await _safe_edit(status, text)

        try:
            result = await generator.generate_kit(
                user=user,
                grade=int(data["grade"]),
                subject=str(data["subject"]),
                topic=str(data["topic"]),
                language=str(data["language"]),
                slides_count=int(data["slides"]),
                source_text=str(data.get("source_text") or ""),
                images=images,
                use_ai_images=bool(data.get("ai_images")),
                job_dir=job_dir,
                progress=progress,
            )

            material_id = await db.create_material(
                user_id=int(user["id"]),
                tg_id=tg_id,
                grade=int(data["grade"]),
                subject=str(data["subject"]),
                topic=str(data["topic"]),
                language=str(data["language"]),
                slides=result.total_slides,
                ai_images=bool(data.get("ai_images")),
                pptx_path=_relative(result.pptx_path),
                docx_path=_relative(result.docx_path),
            )
            await db.record_usage(int(user["id"]))
            log.info(
                "Material #%s tayyorlandi: %s (%s-sinf, %s)",
                material_id,
                data["topic"],
                data["grade"],
                data["subject"],
            )

            await _safe_edit(status, GENERATION_DONE)
            await _send_result(status, is_admin, result)

            if await state.get_state() == NewLesson.generating.state:
                await state.clear()
        except AIError as exc:
            log.warning(
                "Material yaratishda AI xatosi: code=%s status=%s %s",
                exc.code,
                exc.status,
                exc,
            )
            await state.set_state(NewLesson.confirm)
            await _safe_edit(
                status,
                ai_error_text(exc.code)
                + "\n\n<i>Qayta urinish uchun tugmani bosing.</i>",
                retry_kb(),
            )
        except Exception:
            log.exception("Material yaratishda kutilmagan xatolik")
            await state.set_state(NewLesson.confirm)
            await _safe_edit(
                status,
                GENERIC_ERROR + "\n\n<i>Qayta urinish uchun tugmani bosing.</i>",
                retry_kb(),
            )
    finally:
        _active_users.discard(tg_id)


__all__ = ["router"]
