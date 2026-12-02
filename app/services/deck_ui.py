from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from lxml import etree
from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

FONT = "Arial"
W, H = 13.333, 7.5


def rgb(value: str) -> RGBColor:
    value = value.lstrip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


INK = rgb("0F172A")
MUTED = rgb("64748B")
LINE = rgb("E2E8F0")
WHITE = rgb("FFFFFF")
BG = rgb("F8FAFC")
SLATE = rgb("94A3B8")
DARK = rgb("1E293B")


@dataclass(frozen=True, slots=True)
class Palette:
    primary: RGBColor
    primary2: RGBColor
    accent: RGBColor
    accent_light: RGBColor
    soft: RGBColor
    ink: RGBColor = INK
    muted: RGBColor = MUTED
    line: RGBColor = LINE
    bg: RGBColor = BG
    white: RGBColor = WHITE


PALETTES = {
    "indigo": Palette(
        primary=rgb("1E1B4B"),
        primary2=rgb("312E81"),
        accent=rgb("4F46E5"),
        accent_light=rgb("A5B4FC"),
        soft=rgb("EEF2FF"),
    ),
    "amber": Palette(
        primary=rgb("0B1220"),
        primary2=rgb("172554"),
        accent=rgb("D97706"),
        accent_light=rgb("FCD34D"),
        soft=rgb("FEF3C7"),
    ),
    "emerald": Palette(
        primary=rgb("022C22"),
        primary2=rgb("064E3B"),
        accent=rgb("059669"),
        accent_light=rgb("6EE7B7"),
        soft=rgb("D1FAE5"),
    ),
    "rose": Palette(
        primary=rgb("2B0A14"),
        primary2=rgb("4C0519"),
        accent=rgb("BE123C"),
        accent_light=rgb("FDA4AF"),
        soft=rgb("FFE4E6"),
    ),
    "sky": Palette(
        primary=rgb("071A33"),
        primary2=rgb("0C4A6E"),
        accent=rgb("0284C7"),
        accent_light=rgb("7DD3FC"),
        soft=rgb("E0F2FE"),
    ),
    "teal": Palette(
        primary=rgb("042F2E"),
        primary2=rgb("115E59"),
        accent=rgb("0F766E"),
        accent_light=rgb("5EEAD4"),
        soft=rgb("CCFBF1"),
    ),
}


def palette_for(subject: str) -> Palette:
    value = (subject or "").lower()
    if any(word in value for word in ("matemat", "algebra", "geometr", "informat")):
        return PALETTES["indigo"]
    if any(word in value for word in ("fizika", "kimyo", "astronom")):
        return PALETTES["sky"]
    if any(word in value for word in ("biolog", "geograf", "tabiiy", "ekolog")):
        return PALETTES["emerald"]
    if any(
        word in value
        for word in ("tarix", "adabiy", "ona tili", "huquq", "falsafa", "san'at", "musiqa")
    ):
        return PALETTES["rose"]
    if any(word in value for word in ("ingliz", "rus tili", "nemis", "fransuz", "til")):
        return PALETTES["amber"]
    return PALETTES["teal"]


# ------------------------------------------------------------------------ primitives


def _set_alpha(shape: object, percent: float) -> None:
    sp_pr = shape._element.spPr
    solid = sp_pr.find(qn("a:solidFill"))
    if solid is None:
        return
    for child in list(solid):
        if child.tag in {qn("a:srgbClr"), qn("a:schemeClr")}:
            alpha = etree.SubElement(child, qn("a:alpha"))
            alpha.set("val", str(int(max(0, min(100, percent)) * 1000)))


def add_shape(
    slide,
    shape_type,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: RGBColor | None = None,
    line: RGBColor | None = None,
    line_width: float = 1.0,
    radius: float | None = None,
    alpha: float | None = None,
):
    shape = slide.shapes.add_shape(
        shape_type, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
        if alpha is not None:
            _set_alpha(shape, alpha)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_width)
    shape.shadow.inherit = False
    if radius is not None and shape_type == MSO_SHAPE.ROUNDED_RECTANGLE:
        shape.adjustments[0] = radius
    return shape


def add_text(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    size: float,
    color: RGBColor = INK,
    bold: bool = False,
    italic: bool = False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    line_spacing: float = 1.05,
    margins: float = 0.0,
    caps: bool = False,
    font: str = FONT,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.vertical_anchor = anchor
    frame.margin_left = Inches(margins)
    frame.margin_right = Inches(margins)
    frame.margin_top = Inches(0)
    frame.margin_bottom = Inches(0)

    lines = str(text or "").split("\n")
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = line_spacing
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line.upper() if caps else line
        font_obj = run.font
        font_obj.name = font
        font_obj.size = Pt(size)
        font_obj.bold = bold
        font_obj.italic = italic
        font_obj.color.rgb = color
    return box


def gradient_bg(slide, color1: RGBColor, color2: RGBColor, angle: float = 135) -> None:
    try:
        fill = slide.background.fill
        fill.gradient()
        fill.gradient_angle = angle
        stops = fill.gradient_stops
        stops[0].color.rgb = color1
        stops[0].position = 0.0
        stops[1].color.rgb = color2
        stops[1].position = 1.0
    except Exception:
        fallback = slide.background.fill
        fallback.solid()
        fallback.fore_color.rgb = color1


def solid_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def slide_background(slide, palette: Palette) -> None:
    solid_bg(slide, palette.bg)
    add_shape(
        slide,
        MSO_SHAPE.OVAL,
        11.4,
        -1.7,
        3.6,
        3.6,
        fill=palette.soft,
    )
    add_shape(
        slide,
        MSO_SHAPE.OVAL,
        -1.9,
        6.2,
        3.0,
        3.0,
        fill=palette.soft,
    )


def card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    palette: Palette,
    *,
    fill: RGBColor | None = None,
    line: RGBColor | None = None,
    radius: float = 0.05,
):
    return add_shape(
        slide,
        MSO_SHAPE.ROUNDED_RECTANGLE,
        x,
        y,
        w,
        h,
        fill=fill or palette.white,
        line=line or palette.line,
        line_width=1.0,
        radius=radius,
    )


def pill(
    slide,
    x: float,
    y: float,
    text: str,
    palette: Palette,
    *,
    size: float = 10,
    fill: RGBColor | None = None,
    color: RGBColor | None = None,
) -> float:
    width = max(0.85, len(text) * size * 0.54 / 72 + 0.38)
    add_shape(
        slide,
        MSO_SHAPE.ROUNDED_RECTANGLE,
        x,
        y,
        width,
        0.32,
        fill=fill or palette.soft,
        radius=0.5,
    )
    add_text(
        slide,
        x,
        y + 0.015,
        width,
        0.28,
        text,
        size=size,
        color=color or palette.accent,
        bold=True,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        caps=True,
    )
    return width


# ---------------------------------------------------------------------- text fitting


def wrap_lines(text: str, size: float, width_in: float) -> int:
    if not text:
        return 1
    chars_per_line = max(6, int((max(0.5, width_in) * 72) / (size * 0.52)))
    words = str(text).split()
    if not words:
        return 1
    lines = 1
    current = 0
    for word in words:
        length = len(word) + (1 if current else 0)
        if current + length > chars_per_line:
            lines += 1
            current = len(word)
        else:
            current += length
    return lines


def text_height(text: str, size: float, width_in: float, spacing: float = 1.22) -> float:
    return wrap_lines(text, size, width_in) * size * spacing / 72


def fit_size(
    items: Sequence[str],
    width_in: float,
    height_in: float,
    *,
    base: float = 18,
    minimum: float = 11,
    gap_in: float = 0.12,
) -> float:
    size = float(base)
    while size > minimum:
        total = sum(text_height(item, size, width_in - 0.32) for item in items)
        total += gap_in * max(0, len(items) - 1)
        if total <= height_in:
            return size
        size -= 1
    return float(minimum)


def add_bullets(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    items: Sequence[str],
    palette: Palette,
    *,
    size: float = 18,
    minimum: float = 11,
    gap: float = 0.14,
    color: RGBColor | None = None,
    marker: str = "dot",
    base: float | None = None,
) -> float:
    clean = [str(item).strip() for item in items if str(item).strip()][:6]
    if not clean:
        return y
    if base is None:
        base = size
    size = fit_size(clean, w, h, base=base, minimum=minimum, gap_in=gap)
    cursor = y
    marker_color = palette.accent
    for item in clean:
        lines = wrap_lines(item, size, w - 0.34)
        line_height = lines * size * 1.3 / 72
        if marker == "dot":
            add_shape(
                slide,
                MSO_SHAPE.OVAL,
                x,
                cursor + size * 0.42 / 72,
                0.085,
                0.085,
                fill=marker_color,
            )
        elif marker == "square":
            add_shape(
                slide,
                MSO_SHAPE.ROUNDED_RECTANGLE,
                x,
                cursor + size * 0.38 / 72,
                0.1,
                0.1,
                fill=marker_color,
                radius=0.25,
            )
        add_text(
            slide,
            x + 0.3,
            cursor,
            w - 0.3,
            line_height + 0.08,
            item,
            size=size,
            color=color or palette.ink,
            line_spacing=1.13,
        )
        cursor += line_height + gap
    return cursor


def add_numbered(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    items: Sequence[str],
    palette: Palette,
    *,
    size: float = 17,
    minimum: float = 10,
    gap: float = 0.16,
    base: float | None = None,
) -> float:
    clean = [str(item).strip() for item in items if str(item).strip()][:6]
    if not clean:
        return y
    if base is not None:
        size = float(base)
    size = fit_size(clean, w - 0.62, h, base=size, minimum=minimum, gap_in=gap)
    cursor = y
    for index, item in enumerate(clean, start=1):
        diameter = 0.4
        add_shape(
            slide,
            MSO_SHAPE.OVAL,
            x,
            cursor,
            diameter,
            diameter,
            fill=palette.accent,
        )
        add_text(
            slide,
            x,
            cursor + 0.005,
            diameter,
            diameter,
            str(index),
            size=12,
            color=WHITE,
            bold=True,
            align=PP_ALIGN.CENTER,
            anchor=MSO_ANCHOR.MIDDLE,
        )
        lines = wrap_lines(item, size, w - 0.66)
        line_height = lines * size * 1.3 / 72
        add_text(
            slide,
            x + 0.62,
            cursor - 0.01,
            w - 0.62,
            line_height + 0.1,
            item,
            size=size,
            color=palette.ink,
            line_spacing=1.12,
        )
        cursor += max(diameter, line_height) + gap
    return cursor


def add_contained_picture(
    slide,
    path: Path,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    border: RGBColor | None = None,
) -> bool:
    try:
        with Image.open(path) as image:
            iw, ih = image.size
    except Exception:
        return False
    if iw <= 0 or ih <= 0:
        return False
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2
    py = y + (h - ph) / 2
    picture = slide.shapes.add_picture(
        str(path), Inches(px), Inches(py), Inches(pw), Inches(ph)
    )
    if border is not None:
        picture.line.color.rgb = border
        picture.line.width = Pt(0.75)
    return True


# -------------------------------------------------------------------------- chrome


def page_footer(
    slide,
    palette: Palette,
    *,
    page: int,
    total: int,
    teacher: str,
    school: str,
) -> None:
    add_shape(slide, MSO_SHAPE.RECTANGLE, 0.62, 7.0, 12.1, 0.012, fill=palette.line)
    left = teacher or "Ustoz AI"
    if school:
        left = f"{left}  •  {school}"
    if len(left) > 78:
        left = left[:77] + "…"
    add_text(
        slide,
        0.62,
        7.08,
        9.6,
        0.24,
        left,
        size=8.5,
        color=palette.muted,
    )
    add_text(
        slide,
        11.2,
        7.08,
        1.5,
        0.24,
        f"{page:02d} / {total:02d}",
        size=8.5,
        color=palette.muted,
        align=PP_ALIGN.RIGHT,
    )


def header(
    slide,
    palette: Palette,
    title: str,
    *,
    subtitle: str = "",
    kicker: str = "",
) -> None:
    add_shape(slide, MSO_SHAPE.RECTANGLE, 0, 0, W, 0.055, fill=palette.accent)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 0.62, 0.58, 0.09, 0.76, fill=palette.accent)
    if kicker:
        add_text(
            slide,
            0.88,
            0.52,
            11.8,
            0.25,
            kicker,
            size=10.5,
            color=palette.accent,
            bold=True,
            caps=True,
        )
    title_size = 30 if len(title) <= 44 else 26 if len(title) <= 60 else 22
    add_text(
        slide,
        0.88,
        0.8,
        11.8,
        0.94,
        title,
        size=title_size,
        color=palette.primary,
        bold=True,
        line_spacing=0.98,
    )
    if subtitle:
        add_text(
            slide,
            0.88,
            1.72,
            11.8,
            0.28,
            subtitle,
            size=12,
            color=palette.muted,
        )
