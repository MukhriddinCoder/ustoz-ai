from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from ..texts import get_slide_labels
from . import deck_ui as ui
from .media import crop_cover
from .deck_ui import (
    LINE,
    WHITE,
    Palette,
    add_bullets,
    add_contained_picture,
    add_numbered,
    add_shape,
    add_text,
    card,
    fit_size,
    gradient_bg,
    header,
    page_footer,
    palette_for,
    pill,
    slide_background,
    text_height,
    wrap_lines,
)

CLOSING_KICKER = {
    "uz": "Dars yakuni",
    "ru": "Итог урока",
    "en": "Lesson complete",
}
HOMEWORK_PILL = {
    "uz": "Keyingi darsgacha",
    "ru": "До следующего урока",
    "en": "Before next lesson",
}


class DeckBuilder:
    def __init__(
        self,
        *,
        content: dict[str, Any],
        out_path: Path,
        teacher_name: str,
        school: str,
        images: Sequence[Path],
        ai_images: dict[int, Path],
        cover_image: Path | None,
        work_dir: Path,
    ) -> None:
        self.content = content
        self.out_path = out_path
        self.teacher = (teacher_name or "").strip()
        self.school = (school or "").strip()
        self.images = [path for path in images if path]
        self.ai_images = dict(ai_images)
        self.cover_image = cover_image
        self.work_dir = work_dir
        self.language = content.get("language", "uz")
        self.grade = int(content.get("grade", 7))
        self.subject = str(content.get("subject", ""))
        self.labels = get_slide_labels(self.language)
        self.palette = palette_for(self.subject)
        self.slides: list[dict[str, Any]] = list(content.get("slides") or [])
        self.total_pages = len(self.slides) + 2
        self.slide_images: dict[int, Path] = {}
        self.prs = Presentation()
        self.prs.slide_width = Inches(ui.W)
        self.prs.slide_height = Inches(ui.H)
        self._assign_images()

    # ------------------------------------------------------------------ helpers

    def _grade_label(self) -> str:
        return {
            "uz": f"{self.grade}-SINF",
            "ru": f"{self.grade} КЛАСС",
            "en": f"GRADE {self.grade}",
        }.get(self.language, f"{self.grade}-SINF")

    def _kicker(self) -> str:
        return f"{self.subject.upper()}  •  {self._grade_label()}"

    def _is_usable_image(self, path: Path | None) -> bool:
        if not path:
            return False
        try:
            from PIL import Image

            with Image.open(path) as image:
                image.verify()
            return True
        except Exception:
            return False

    def _assign_images(self) -> None:
        available = []
        for path in self.images:
            if self._is_usable_image(path):
                available.append(path)

        for index, path in list(self.ai_images.items()):
            if 0 <= index < len(self.slides) and self._is_usable_image(path):
                self.slide_images[index] = path
            self.ai_images.pop(index, None)

        for index, slide in enumerate(self.slides):
            if index in self.slide_images:
                continue
            if slide.get("layout") == "image_text" and available:
                self.slide_images[index] = available.pop(0)

        for index, slide in enumerate(self.slides):
            if index in self.slide_images:
                continue
            if slide.get("layout") == "bullets" and len(slide.get("bullets") or []) <= 4:
                if available:
                    self.slide_images[index] = available.pop(0)

        self.images = available

    def _new_slide(self):
        return self.prs.slides.add_slide(self.prs.slide_layouts[6])

    def _image_panel(
        self,
        slide,
        image: Path,
        x: float,
        y: float,
        w: float,
        h: float,
        caption: str,
    ) -> None:
        card(slide, x, y, w, h, self.palette, fill=self.palette.soft, line=self.palette.line)
        caption_h = 0.58 if caption else 0.14
        add_contained_picture(
            slide,
            image,
            x + 0.16,
            y + 0.16,
            w - 0.32,
            h - 0.16 - caption_h,
            border=self.palette.line,
        )
        if caption:
            add_text(
                slide,
                x + 0.18,
                y + h - caption_h,
                w - 0.36,
                caption_h - 0.08,
                caption,
                size=9.2,
                color=self.palette.muted,
                align=PP_ALIGN.CENTER,
                anchor=MSO_ANCHOR.MIDDLE,
                line_spacing=1.02,
            )

    # -------------------------------------------------------------------- cover

    def _add_cover(self) -> None:
        slide = self._new_slide()
        gradient_bg(slide, self.palette.primary, self.palette.primary2, angle=120)

        has_image = False
        if self._is_usable_image(self.cover_image):
            try:
                width_in = 4.45
                aspect = width_in / ui.H
                cropped = crop_cover(
                    self.cover_image,  # type: ignore[arg-type]
                    self.work_dir / "cover_crop.jpg",
                    aspect,
                )
                slide.shapes.add_picture(
                    str(cropped), Inches(ui.W - width_in), Inches(0),
                    Inches(width_in), Inches(ui.H),
                )
                add_shape(
                    slide,
                    MSO_SHAPE.RECTANGLE,
                    ui.W - width_in,
                    0,
                    width_in,
                    ui.H,
                    fill=self.palette.primary,
                    alpha=22,
                )
                add_shape(
                    slide, MSO_SHAPE.RECTANGLE, ui.W - width_in - 0.07, 0, 0.07, ui.H,
                    fill=self.palette.accent_light,
                )
                has_image = True
            except Exception:
                has_image = False

        if not has_image:
            add_shape(
                slide,
                MSO_SHAPE.OVAL,
                8.55,
                1.05,
                5.3,
                5.3,
                fill=None,
                line=self.palette.accent_light,
                line_width=2,
            )
            add_shape(
                slide,
                MSO_SHAPE.OVAL,
                9.8,
                2.3,
                2.8,
                2.8,
                fill=self.palette.accent_light,
                alpha=12,
                line=None,
            )
            add_text(
                slide,
                8.55,
                2.1,
                5.3,
                3.0,
                str(self.grade),
                size=170,
                color=self.palette.accent_light,
                bold=True,
                align=PP_ALIGN.CENTER,
                anchor=MSO_ANCHOR.MIDDLE,
            )
            add_text(
                slide,
                8.55,
                5.05,
                5.3,
                0.35,
                self._grade_label(),
                size=13,
                color=WHITE,
                bold=True,
                align=PP_ALIGN.CENTER,
                caps=True,
            )

        add_text(
            slide,
            0.85,
            0.62,
            7.2,
            0.3,
            "USTOZ AI",
            size=12,
            color=self.palette.accent_light,
            bold=True,
            caps=True,
        )
        add_shape(
            slide, MSO_SHAPE.RECTANGLE, 0.85, 1.02, 0.55, 0.05, fill=self.palette.accent
        )

        add_text(
            slide,
            0.85,
            1.35,
            7.2,
            0.3,
            self._kicker(),
            size=11,
            color=self.palette.accent_light,
            bold=True,
            caps=True,
        )

        title = str(self.content.get("lesson_title") or self.content.get("topic") or "")
        width = 7.35 if has_image else 10.7
        title_size = 42 if len(title) <= 38 else 36 if len(title) <= 55 else 31
        title_height = wrap_lines(title, title_size, width) * title_size * 1.16 / 72
        add_text(
            slide,
            0.85,
            1.9,
            width,
            title_height + 0.3,
            title,
            size=title_size,
            color=WHITE,
            bold=True,
            line_spacing=0.97,
        )

        subtitle = str(self.content.get("subtitle") or "")
        subtitle_y = min(4.9, 1.9 + title_height + 0.22)
        if subtitle:
            add_text(
                slide,
                0.85,
                subtitle_y,
                width,
                0.85,
                subtitle,
                size=16,
                color=ui.rgb("CBD5E1"),
                line_spacing=1.1,
            )

        line_y = 5.85
        add_shape(
            slide, MSO_SHAPE.RECTANGLE, 0.85, line_y, 0.55, 0.04,
            fill=self.palette.accent_light,
        )
        add_text(
            slide,
            0.85,
            line_y + 0.18,
            width,
            0.3,
            self.teacher or "Ustoz AI",
            size=14,
            color=WHITE,
            bold=True,
        )
        meta = self.school
        if meta:
            add_text(
                slide, 0.85, line_y + 0.55, width, 0.3, meta,
                size=11.5, color=ui.rgb("CBD5E1"),
            )
        add_text(
            slide,
            0.85,
            line_y + 0.9,
            width,
            0.28,
            self.content.get("date_text", ""),
            size=10,
            color=ui.rgb("94A3B8"),
        )

        note = self.content.get("cover_note") or ""
        if note:
            slide.notes_slide.notes_text_frame.text = str(note)

    # ---------------------------------------------------------------- backgrounds

    def _prepare_slide(self):
        slide = self._new_slide()
        slide_background(slide, self.palette)
        return slide

    # ------------------------------------------------------------------- layouts

    def _add_objectives(self, slide, data: dict[str, Any], page: int) -> None:
        header(
            slide,
            self.palette,
            data["title"] or self.labels["objectives"],
            subtitle=data.get("subtitle", ""),
            kicker=self._kicker(),
        )
        groups = self.content.get("objectives") or {}
        cards = [
            ("educational", self.labels["educational"]),
            ("developing", self.labels["developing"]),
            ("upbringing", self.labels["upbringing"]),
        ]
        card_w = 3.82
        gap = 0.27
        x = 0.62
        for index, (key, label) in enumerate(cards):
            y = 2.2
            card(slide, x, y, card_w, 4.55, self.palette)
            add_shape(
                slide, MSO_SHAPE.OVAL, x + 0.24, y + 0.24, 0.42, 0.42,
                fill=self.palette.accent,
            )
            add_text(
                slide, x + 0.24, y + 0.255, 0.42, 0.38,
                str(index + 1), size=13, color=WHITE, bold=True,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            )
            add_text(
                slide, x + 0.78, y + 0.28, card_w - 0.95, 0.35,
                label, size=10.5, color=self.palette.accent, bold=True, caps=True,
            )
            add_bullets(
                slide,
                x + 0.24,
                y + 1.02,
                card_w - 0.48,
                3.3,
                groups.get(key) or [],
                self.palette,
                base=14.5,
                minimum=9.5,
                gap=0.13,
            )
            x += card_w + gap
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    def _add_terms(self, slide, data: dict[str, Any], page: int) -> None:
        items = list(self.content.get("key_terms") or [])[:6]
        if not items:
            self._add_bullets_layout(slide, data, page)
            return
        header(
            slide,
            self.palette,
            data["title"] or self.labels["terms"],
            subtitle=data.get("subtitle", ""),
            kicker=self._kicker(),
        )

        columns = 2
        rows = math.ceil(len(items) / columns)
        card_w = 5.94
        card_h = min(1.62, (4.55 - 0.16 * (rows - 1)) / max(1, rows))
        start_y = 2.2
        for index, item in enumerate(items):
            row = index // columns
            col = index % columns
            x = 0.62 + col * (card_w + 0.22)
            y = start_y + row * (card_h + 0.16)
            card(slide, x, y, card_w, card_h, self.palette)
            add_shape(
                slide, MSO_SHAPE.RECTANGLE, x, y + 0.18, 0.07, card_h - 0.36,
                fill=self.palette.accent,
            )
            add_text(
                slide, x + 0.26, y + 0.14, card_w - 0.5, 0.35,
                item.get("term", ""), size=12.8, color=self.palette.primary,
                bold=True,
            )
            definition = item.get("definition", "")
            def_size = fit_size(
                [definition], card_w - 0.5, card_h - 0.56,
                base=10.6, minimum=8.6, gap_in=0,
            )
            add_text(
                slide, x + 0.26, y + 0.55, card_w - 0.5, card_h - 0.65,
                definition, size=def_size, color=self.palette.muted, line_spacing=1.1,
            )
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    def _add_quiz(self, slide, data: dict[str, Any], page: int) -> None:
        items = list(self.content.get("quiz") or [])[:4]
        if not items:
            self._add_bullets_layout(slide, data, page)
            return
        header(
            slide,
            self.palette,
            data["title"] or self.labels["quiz"],
            subtitle=data.get("subtitle", ""),
            kicker=self._kicker(),
        )

        single_column = len(items) <= 2
        card_w = 12.1 if single_column else 5.94
        columns = 1 if single_column else 2
        rows = math.ceil(len(items) / columns)
        card_h = min(2.15, (4.55 - 0.18 * (rows - 1)) / max(1, rows))
        for index, item in enumerate(items):
            row = index // columns
            col = index % columns
            x = 0.62 + col * (card_w + 0.22)
            y = 2.2 + row * (card_h + 0.18)
            card(slide, x, y, card_w, card_h, self.palette)
            add_shape(
                slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.22, y + 0.2, 0.4, 0.4,
                fill=self.palette.soft, radius=0.3,
            )
            add_text(
                slide, x + 0.22, y + 0.21, 0.4, 0.38,
                f"{index + 1}", size=12, color=self.palette.accent,
                bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            )
            question = item.get("question", "")
            q_size = fit_size(
                [question], card_w - 0.9, card_h * 0.5,
                base=14, minimum=10.5, gap_in=0,
            )
            add_text(
                slide, x + 0.76, y + 0.18, card_w - 0.98, card_h * 0.52,
                question, size=q_size, color=self.palette.ink, bold=True,
                line_spacing=1.08,
            )
            answer = item.get("answer", "")
            add_text(
                slide,
                x + 0.76,
                y + card_h * 0.62,
                card_w - 0.98,
                card_h * 0.32,
                f"{self.labels['answer']}: {answer}",
                size=11.2,
                color=self.palette.accent,
                line_spacing=1.05,
            )
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    def _add_activity(self, slide, data: dict[str, Any], page: int) -> None:
        header(
            slide,
            self.palette,
            data["title"] or self.labels["activity"],
            subtitle=data.get("subtitle", ""),
            kicker=self._kicker(),
        )
        add_numbered(
            slide,
            0.62,
            2.22,
            12.1,
            4.55,
            data.get("bullets") or [],
            self.palette,
            base=18,
            minimum=11,
            gap=0.22,
        )
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    def _add_summary(self, slide, data: dict[str, Any], page: int) -> None:
        header(
            slide,
            self.palette,
            data["title"] or self.labels["summary"],
            subtitle=data.get("subtitle", ""),
            kicker=self._kicker(),
        )
        add_bullets(
            slide,
            0.62,
            2.2,
            12.1,
            4.6,
            data.get("bullets") or [],
            self.palette,
            base=20,
            minimum=12,
            gap=0.2,
            marker="square",
        )
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    def _add_homework(self, slide, data: dict[str, Any], page: int) -> None:
        header(
            slide,
            self.palette,
            data["title"] or self.labels["homework"],
            subtitle="",
            kicker=self._kicker(),
        )
        card(
            slide, 0.62, 2.2, 12.1, 4.42, self.palette,
            fill=self.palette.soft, line=self.palette.accent_light,
        )
        add_shape(
            slide, MSO_SHAPE.RECTANGLE, 0.75, 2.4, 0.08, 4.02, fill=self.palette.accent
        )
        items = data.get("bullets") or []
        if len(items) == 1 and len(items[0]) > 130:
            add_text(
                slide, 1.05, 2.5, 11.2, 3.35,
                items[0], size=18, color=self.palette.ink, line_spacing=1.2,
            )
        else:
            add_numbered(
                slide, 1.02, 2.55, 11.2, 3.35, items,
                self.palette, base=18, minimum=11, gap=0.2,
            )
        pill(
            slide,
            1.05,
            6.12,
            HOMEWORK_PILL.get(self.language, HOMEWORK_PILL["uz"]),
            self.palette,
            size=9.5,
            fill=self.palette.white,
        )
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    def _add_two_columns(self, slide, data: dict[str, Any], page: int) -> None:
        header(
            slide,
            self.palette,
            data["title"] or "",
            subtitle=data.get("subtitle", ""),
            kicker=self._kicker(),
        )
        columns = [
            (data.get("left_title"), data.get("left_bullets") or []),
            (data.get("right_title"), data.get("right_bullets") or []),
        ]
        for index, (title, bullets) in enumerate(columns):
            x = 0.62 + index * 6.16
            card(slide, x, 2.2, 5.95, 4.55, self.palette)
            add_shape(
                slide, MSO_SHAPE.RECTANGLE, x, 2.35, 0.07, 4.25,
                fill=self.palette.accent if index == 0 else self.palette.primary2,
            )
            add_text(
                slide,
                x + 0.28,
                2.4,
                5.35,
                0.55,
                title or "",
                size=15,
                color=self.palette.primary,
                bold=True,
                line_spacing=1.0,
            )
            add_bullets(
                slide,
                x + 0.28,
                3.05,
                5.35,
                3.5,
                bullets,
                self.palette,
                base=15,
                minimum=10,
                gap=0.13,
            )
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    def _add_bullets_layout(self, slide, data: dict[str, Any], page: int) -> None:
        header(
            slide,
            self.palette,
            data["title"] or "",
            subtitle=data.get("subtitle", ""),
            kicker=self._kicker(),
        )
        image = self.slide_images.get(int(data.get("index", -1)))
        if image:
            add_bullets(
                slide,
                0.62,
                2.2,
                6.45,
                4.6,
                data.get("bullets") or [],
                self.palette,
                base=20,
                minimum=12,
                gap=0.17,
            )
            self._image_panel(
                slide,
                image,
                7.48,
                2.2,
                5.24,
                4.55,
                data.get("image_caption", ""),
            )
        else:
            add_bullets(
                slide,
                0.62,
                2.2,
                12.1,
                4.6,
                data.get("bullets") or [],
                self.palette,
                base=20,
                minimum=12,
                gap=0.18,
            )
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    def _add_image_text(self, slide, data: dict[str, Any], page: int) -> None:
        image = self.slide_images.get(int(data.get("index", -1)))
        if not image:
            self._add_bullets_layout(slide, data, page)
            return
        header(
            slide,
            self.palette,
            data["title"] or "",
            subtitle=data.get("subtitle", ""),
            kicker=self._kicker(),
        )
        add_bullets(
            slide,
            0.62,
            2.2,
            6.45,
            4.55,
            data.get("bullets") or [],
            self.palette,
            base=20,
            minimum=12,
            gap=0.17,
        )
        self._image_panel(
            slide,
            image,
            7.48,
            2.2,
            5.24,
            4.55,
            data.get("image_caption", ""),
        )
        page_footer(
            slide,
            self.palette,
            page=page,
            total=self.total_pages,
            teacher=self.teacher,
            school=self.school,
        )

    # ------------------------------------------------------------------- closing

    def _add_closing(self) -> None:
        slide = self._new_slide()
        gradient_bg(slide, self.palette.primary2, self.palette.primary, angle=45)
        add_shape(
            slide, MSO_SHAPE.OVAL, 9.6, -1.5, 5.2, 5.2,
            fill=None, line=self.palette.accent_light, line_width=1.5,
        )
        add_shape(
            slide, MSO_SHAPE.OVAL, 11.1, 4.9, 3.2, 3.2,
            fill=self.palette.accent_light, alpha=10, line=None,
        )
        add_text(
            slide,
            0.9,
            1.0,
            10.5,
            0.3,
            CLOSING_KICKER.get(self.language, CLOSING_KICKER["uz"]),
            size=11,
            color=self.palette.accent_light,
            bold=True,
            caps=True,
        )
        add_shape(
            slide, MSO_SHAPE.RECTANGLE, 0.9, 1.42, 0.55, 0.05,
            fill=self.palette.accent_light,
        )
        add_text(
            slide,
            0.9,
            1.75,
            10.8,
            1.1,
            self.labels["thanks"],
            size=56,
            color=WHITE,
            bold=True,
        )
        reflection = str(
            (self.content.get("lesson_plan") or {}).get("reflection") or ""
        ).strip()
        if reflection:
            add_shape(
                slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.9, 3.35, 10.9, 1.55,
                fill=WHITE, alpha=8, radius=0.06, line=None,
            )
            add_text(
                slide,
                1.18,
                3.58,
                10.3,
                1.15,
                reflection,
                size=18,
                color=ui.rgb("E2E8F0"),
                line_spacing=1.15,
            )
        add_text(
            slide,
            0.9,
            6.05,
            8.0,
            0.3,
            self.teacher or "Ustoz AI",
            size=13,
            color=WHITE,
            bold=True,
        )
        if self.school:
            add_text(
                slide, 0.9, 6.38, 8.0, 0.3, self.school,
                size=10.5, color=ui.rgb("CBD5E1"),
            )
        add_text(
            slide,
            9.6,
            6.55,
            2.9,
            0.28,
            self.labels["prepared_with"],
            size=8.5,
            color=ui.rgb("94A3B8"),
            align=PP_ALIGN.RIGHT,
        )

    # ---------------------------------------------------------------------- build

    def build(self) -> Path:
        self._add_cover()
        for position, data in enumerate(self.slides):
            slide = self._prepare_slide()
            layout = data.get("layout")
            page = position + 2
            if layout == "objectives":
                self._add_objectives(slide, data, page)
            elif layout == "terms":
                self._add_terms(slide, data, page)
            elif layout == "quiz":
                self._add_quiz(slide, data, page)
            elif layout == "activity":
                self._add_activity(slide, data, page)
            elif layout == "summary":
                self._add_summary(slide, data, page)
            elif layout == "homework":
                self._add_homework(slide, data, page)
            elif layout == "two_columns":
                self._add_two_columns(slide, data, page)
            elif layout == "image_text":
                self._add_image_text(slide, data, page)
            else:
                self._add_bullets_layout(slide, data, page)

            note = str(data.get("notes") or "").strip()
            if note:
                slide.notes_slide.notes_text_frame.text = note

        self._add_closing()
        self.out_path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(self.out_path))
        return self.out_path


def build_presentation(
    *,
    content: dict[str, Any],
    out_path: Path,
    teacher_name: str,
    school: str,
    images: Sequence[Path],
    ai_images: dict[int, Path],
    cover_image: Path | None,
    work_dir: Path,
) -> Path:
    builder = DeckBuilder(
        content=content,
        out_path=out_path,
        teacher_name=teacher_name,
        school=school,
        images=images,
        ai_images=ai_images,
        cover_image=cover_image,
        work_dir=work_dir,
    )
    return builder.build()
