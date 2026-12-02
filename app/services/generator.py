from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable, Sequence
from uuid import uuid4

from ..config import settings
from ..texts import date_text
from . import openrouter
from .content import normalize_content
from .lesson_plan import build_lesson_plan
from .media import remove_tree, safe_filename
from .openrouter import AIError
from .presentation import build_presentation

log = logging.getLogger(__name__)

ProgressCallback = Callable[[str], Awaitable[None]]


@dataclass(slots=True)
class KitResult:
    pptx_path: Path
    docx_path: Path
    content: dict[str, Any]
    images_used: int
    ai_images_used: int
    display_base: str
    total_slides: int


def _image_prompt(kind: str, content: dict[str, Any], slide: dict[str, Any] | None) -> str:
    topic = content.get("topic") or content.get("lesson_title")
    subject = content.get("subject")
    grade = content.get("grade")
    if kind == "cover":
        return (
            f"Wide hero illustration introducing the school lesson '{topic}' "
            f"for {subject}, grade {grade}. Inspiring, clean, modern classroom "
            f"visual metaphor, no people's faces, no text."
        )
    title = (slide or {}).get("title", "")
    caption = (slide or {}).get("image_caption", "")
    detail = caption or title
    return (
        f"Educational illustration for a slide titled '{title}' in a lesson "
        f"about '{topic}' ({subject}, grade {grade}). It should visually explain: "
        f"{detail}. Clear flat vector style, labeled only with shapes and icons, "
        f"no words, no letters."
    )


async def _generate_ai_images(
    *,
    cfg: openrouter.AIConfig,
    content: dict[str, Any],
    job_dir: Path,
    progress: ProgressCallback,
) -> tuple[Path | None, dict[int, Path], int]:
    cover: Path | None = None
    slide_images: dict[int, Path] = {}
    if not cfg.image_model:
        return cover, slide_images, 0

    candidates: list[tuple[int, dict[str, Any]]] = []
    for index, slide in enumerate(content.get("slides") or []):
        if slide.get("layout") == "image_text":
            candidates.append((index, slide))
        if len(candidates) >= 2:
            break
    if len(candidates) < 2:
        for index, slide in enumerate(content.get("slides") or []):
            if index in {item[0] for item in candidates}:
                continue
            if slide.get("layout") == "bullets" and len(slide.get("bullets") or []) <= 4:
                candidates.append((index, slide))
            if len(candidates) >= 2:
                break

    jobs: list[tuple[str, int, dict[str, Any] | None]] = [("cover", -1, None)]
    for index, slide in candidates[:2]:
        jobs.append(("slide", index, slide))

    done = 0
    for kind, index, slide in jobs:
        if kind == "cover":
            target = job_dir / "ai_cover.png"
        else:
            target = job_dir / f"ai_slide_{index}.png"
        prompt = _image_prompt(kind, content, slide)
        try:
            result = await openrouter.generate_illustration(cfg, prompt, target)
        except Exception:
            log.exception("AI illyustratsiya yaratishda kutilmagan xato")
            result = None
        done += 1
        try:
            await progress(
                f"🎨 <b>Illyustratsiyalar yaratilmoqda...</b>\n\n"
                f"2/3 · Slaydlar uchun rasmlar tayyorlanmoqda ({done}/{len(jobs)})."
            )
        except Exception:
            pass
        if result is None:
            continue
        if kind == "cover":
            cover = result
        else:
            slide_images[index] = result

    return cover, slide_images, (1 if cover else 0) + len(slide_images)


async def generate_kit(
    *,
    user: Any,
    grade: int,
    subject: str,
    topic: str,
    language: str,
    slides_count: int,
    source_text: str,
    images: Sequence[Path],
    use_ai_images: bool,
    job_dir: Path,
    progress: ProgressCallback,
) -> KitResult:
    cfg = await openrouter.load_config()
    if not cfg.ready:
        raise AIError("OpenRouter API kaliti kiritilmagan", code="no_key")

    await progress(
        "⏳ <b>Material tayyorlanmoqda...</b>\n\n"
        "1/3 · Dars mazmuni AI yordamida yozilmoqda. Bu 30–90 soniya olishi mumkin."
    )

    raw = await openrouter.generate_lesson(
        grade=grade,
        subject=subject,
        topic=topic,
        language=language,
        slides_count=slides_count,
        source_text=source_text,
        teacher_name=str(user["full_name"] or ""),
        school=str(user["school"] or ""),
    )

    try:
        content = normalize_content(
            raw,
            {
                "grade": grade,
                "subject": subject,
                "topic": topic,
                "language": language,
                "slides_count": slides_count,
            },
        )
    except ValueError as exc:
        log.error("Kontentni normallashtirish xatosi: %s", exc)
        raise AIError("AI dars mazmuni to'liq emas", code="content") from exc

    content["date_text"] = date_text()
    content["cover_note"] = (
        "Muqova slaydi. Dars mavzusi, sinf va fan nomini e'lon qilib, "
        "o'quvchilarda qiziqish uyg'oting."
    )

    valid_images = [Path(path) for path in images if Path(path).exists()]
    ai_cover: Path | None = None
    ai_slide_images: dict[int, Path] = {}
    ai_images_used = 0
    if use_ai_images and cfg.ai_images:
        ai_cover, ai_slide_images, ai_images_used = await _generate_ai_images(
            cfg=cfg,
            content=content,
            job_dir=job_dir,
            progress=progress,
        )

    cover_image: Path | None = ai_cover
    content_images = list(valid_images)
    if cover_image is None and content_images:
        cover_image = content_images.pop(0)

    await progress(
        "🧩 <b>Fayllar yig'ilmoqda...</b>\n\n"
        "3/3 · Prezentatsiya va dars ishlanmasi chiroyli formatlanmoqda."
    )

    output_dir = settings.output_dir / str(user["tg_id"])
    output_dir.mkdir(parents=True, exist_ok=True)
    display_base = safe_filename(f"{grade}-sinf {topic}", fallback=f"{grade}-sinf dars")
    suffix = uuid4().hex[:6]
    pptx_path = output_dir / f"{display_base}_{suffix}.pptx"
    docx_path = output_dir / f"{display_base}_{suffix}_dars_ishlanmasi.docx"

    teacher_name = str(user["full_name"] or "")
    school = str(user["school"] or "")

    def _build_files() -> None:
        build_presentation(
            content=content,
            out_path=pptx_path,
            teacher_name=teacher_name,
            school=school,
            images=content_images,
            ai_images=ai_slide_images,
            cover_image=cover_image,
            work_dir=job_dir,
        )
        build_lesson_plan(
            content=content,
            out_path=docx_path,
            teacher_name=teacher_name,
            school=school,
            date_str=date_text(),
        )

    await asyncio.to_thread(_build_files)
    remove_tree(job_dir)

    return KitResult(
        pptx_path=pptx_path,
        docx_path=docx_path,
        content=content,
        images_used=len(valid_images),
        ai_images_used=ai_images_used,
        display_base=display_base,
        total_slides=len(content.get("slides") or []) + 2,
    )
