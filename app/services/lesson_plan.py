from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from ..texts import get_doc_labels

PRIMARY = RGBColor(0x1F, 0x29, 0x37)
ACCENT = RGBColor(0x0F, 0x76, 0x6E)
MUTED = RGBColor(0x64, 0x74, 0x8B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT_BODY = "Times New Roman"
FONT_HEAD = "Arial"
PAGE_WIDTH_CM = 18.0

PAGE_WORD = {"uz": "sahifa", "ru": "стр.", "en": "page"}


def _set_font(run, name: str, size: float, *, bold: bool = False, italic: bool = False,
              color: RGBColor | None = None) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color
    r_pr = run._element.get_or_add_rPr()
    fonts = r_pr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        r_pr.append(fonts)
    fonts.set(qn("w:ascii"), name)
    fonts.set(qn("w:hAnsi"), name)
    fonts.set(qn("w:cs"), name)
    fonts.set(qn("w:eastAsia"), name)


def _shade_cell(cell, color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    existing = tc_pr.find(qn("w:shd"))
    if existing is not None:
        tc_pr.remove(existing)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tc_pr.insert_element_before(
        shd,
        "w:noWrap",
        "w:tcMar",
        "w:textDirection",
        "w:tcFitText",
        "w:vAlign",
        "w:hideMark",
    )


def _cell_margins(cell, top: float = 0.07, bottom: float = 0.07,
                  left: float = 0.12, right: float = 0.12) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    existing = tc_pr.find(qn("w:tcMar"))
    if existing is not None:
        tc_pr.remove(existing)
    margins = OxmlElement("w:tcMar")
    for side, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(int(value * 567)))
        node.set(qn("w:type"), "dxa")
        margins.append(node)
    tc_pr.insert_element_before(
        margins,
        "w:textDirection",
        "w:tcFitText",
        "w:vAlign",
        "w:hideMark",
    )


def _set_cell(
    cell,
    text: str,
    *,
    bold: bool = False,
    size: float = 9.5,
    color: RGBColor | None = None,
    fill: str | None = None,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    italic: bool = False,
    font: str = FONT_BODY,
) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = align
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(1)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(str(text or ""))
    _set_font(run, font, size, bold=bold, italic=italic, color=color)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if fill:
        _shade_cell(cell, fill)
    _cell_margins(cell)


def _table_layout(table, widths_cm: Sequence[float], *, borders: bool = True) -> None:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # autofit=False python-pptx/docx tomonidan kerakli joyga w:tblLayout qo'shadi.
    table.autofit = False
    tbl_pr = table._tbl.tblPr

    if borders:
        existing = tbl_pr.find(qn("w:tblBorders"))
        if existing is not None:
            tbl_pr.remove(existing)
        border = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            node = OxmlElement(f"w:{edge}")
            node.set(qn("w:val"), "single")
            node.set(qn("w:sz"), "4")
            node.set(qn("w:space"), "0")
            node.set(qn("w:color"), "CBD5E1")
            border.append(node)
        tbl_pr.insert_element_before(
            border,
            "w:shd",
            "w:tblLayout",
            "w:tblCellMar",
            "w:tblLook",
            "w:tblCaption",
            "w:tblDescription",
        )

    for row in table.rows:
        for index, width in enumerate(widths_cm):
            if index < len(row.cells):
                row.cells[index].width = Cm(width)
    for index, width in enumerate(widths_cm):
        if index < len(table.columns):
            table.columns[index].width = Cm(width)


def _repeat_header(table) -> None:
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def _add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    field_begin = OxmlElement("w:fldChar")
    field_begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = "PAGE"
    field_end = OxmlElement("w:fldChar")
    field_end.set(qn("w:fldCharType"), "end")
    run._r.append(field_begin)
    run._r.append(instruction)
    run._r.append(field_end)
    _set_font(run, FONT_BODY, 8, color=MUTED)


def _add_paragraph(doc, text: str, *, size: float = 11, bold: bool = False,
                   italic: bool = False, color: RGBColor | None = None,
                   align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after: float = 4,
                   indent: float = 0, first_line: float = 0):
    paragraph = doc.add_paragraph()
    paragraph.alignment = align
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.line_spacing = 1.12
    if indent:
        paragraph.paragraph_format.left_indent = Cm(indent)
    if first_line:
        paragraph.paragraph_format.first_line_indent = Cm(first_line)
    run = paragraph.add_run(str(text))
    _set_font(run, FONT_BODY, size, bold=bold, italic=italic, color=color)
    return paragraph


def _add_heading(doc, text: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(12)
    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run(text.upper())
    _set_font(run, FONT_HEAD, 10.5, bold=True, color=ACCENT)
    p_pr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), "0F766E")
    borders.append(bottom)
    p_pr.insert_element_before(
        borders,
        "w:shd",
        "w:tabs",
        "w:spacing",
        "w:ind",
        "w:jc",
        "w:rPr",
    )


def _add_bullet(doc, text: str, *, size: float = 10.5) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.55)
    paragraph.paragraph_format.first_line_indent = Cm(-0.4)
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.line_spacing = 1.1
    marker = paragraph.add_run("•  ")
    _set_font(marker, FONT_BODY, size, bold=True, color=ACCENT)
    run = paragraph.add_run(str(text))
    _set_font(run, FONT_BODY, size)


def _add_numbered(doc, number: int, text: str, *, size: float = 10.5) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.55)
    paragraph.paragraph_format.first_line_indent = Cm(-0.55)
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.line_spacing = 1.1
    run = paragraph.add_run(f"{number}.  ")
    _set_font(run, FONT_HEAD, size, bold=True, color=ACCENT)
    _set_font(paragraph.add_run(str(text)), FONT_BODY, size)


def _info_table(doc, labels: dict[str, str], subject: str, grade: int,
                teacher: str, date: str, topic: str) -> None:
    table = doc.add_table(rows=3, cols=4)
    table.style = "Table Grid"
    _table_layout(table, [3.0, 6.0, 3.2, 5.8])

    values = [
        (labels["subject"], subject, labels["grade"], str(grade)),
        (labels["teacher"], teacher or "—", labels["date"], date),
    ]
    for row_index, row_values in enumerate(values):
        for column, value in enumerate(row_values):
            cell = table.cell(row_index, column)
            is_label = column % 2 == 0
            _set_cell(
                cell,
                value,
                bold=is_label,
                size=9.5 if is_label else 10,
                color=PRIMARY if is_label else None,
                fill="F1F5F9" if is_label else None,
                font=FONT_HEAD if is_label else FONT_BODY,
            )

    merged = table.cell(2, 0).merge(table.cell(2, 3))
    _set_cell(merged, f"{labels['topic']}: {topic}", bold=True, size=11,
              color=PRIMARY, fill="E6FFFA")
    _repeat_header(table)


def _two_column_info(doc, rows: Sequence[tuple[str, str]]) -> None:
    table = doc.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    _table_layout(table, [4.4, 13.6])
    for index, (label, value) in enumerate(rows):
        _set_cell(
            table.cell(index, 0), label, bold=True, size=9.5,
            color=PRIMARY, fill="F1F5F9", font=FONT_HEAD,
        )
        _set_cell(table.cell(index, 1), value, size=10)


def build_lesson_plan(
    *,
    content: dict[str, Any],
    out_path: Path,
    teacher_name: str,
    school: str,
    date_str: str,
) -> Path:
    language = content.get("language", "uz")
    labels = get_doc_labels(language)
    plan = content.get("lesson_plan") or {}
    objectives = content.get("objectives") or {}
    grade = int(content.get("grade", 7))
    subject = str(content.get("subject", ""))
    topic = str(content.get("topic", ""))

    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.5)
    section.bottom_margin = Cm(1.5)
    section.left_margin = Cm(1.5)
    section.right_margin = Cm(1.5)
    section.footer_distance = Cm(0.8)

    normal = doc.styles["Normal"]
    normal.font.name = FONT_BODY
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.12

    # ---------------------------------------------------------------- title block
    if school:
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(2)
        run = paragraph.add_run(school.upper())
        _set_font(run, FONT_HEAD, 9.5, bold=True, color=MUTED)

    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(labels["doc_title"])
    _set_font(run, FONT_HEAD, 20, bold=True, color=PRIMARY)
    r_pr = run._element.get_or_add_rPr()
    spacing = OxmlElement("w:spacing")
    spacing.set(qn("w:val"), "40")
    r_pr.insert_element_before(
        spacing, "w:w", "w:kern", "w:position", "w:sz", "w:szCs"
    )

    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(topic)
    _set_font(run, FONT_HEAD, 13.5, bold=True, color=ACCENT)

    rule = doc.add_paragraph()
    rule.paragraph_format.space_after = Pt(8)
    p_pr = rule._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "1F2937")
    borders.append(bottom)
    p_pr.insert_element_before(
        borders,
        "w:shd",
        "w:tabs",
        "w:spacing",
        "w:ind",
        "w:jc",
        "w:rPr",
    )

    _info_table(doc, labels, subject, grade, teacher_name, date_str, topic)

    # ------------------------------------------------------------------ objectives
    _add_heading(doc, f"1. {labels['objectives']}")
    for key, label_key in (
        ("educational", "educational"),
        ("developing", "developing"),
        ("upbringing", "upbringing"),
    ):
        items = objectives.get(key) or []
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.keep_with_next = True
        run = paragraph.add_run(labels[label_key])
        _set_font(run, FONT_HEAD, 10, bold=True, color=PRIMARY)
        for item in items:
            _add_bullet(doc, item, size=10.5)

    # ------------------------------------------------------------------- overview
    _add_heading(doc, f"2. {labels['general']}")
    methods = ", ".join(plan.get("methods") or [])
    equipment = ", ".join(plan.get("equipment") or [])
    duration = plan.get("duration_minutes") or 45
    _two_column_info(
        doc,
        [
            (labels["lesson_type"], str(plan.get("lesson_type") or "—")),
            (labels["duration"], f"{duration} {labels['minutes']}"),
            (labels["methods"], methods or "—"),
            (labels["equipment"], equipment or "—"),
        ],
    )

    # ------------------------------------------------------------- process table
    _add_heading(doc, f"3. {labels['process']}")
    stages = plan.get("stages") or []
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    widths = [3.2, 1.9, 5.3, 5.3, 2.3]
    _table_layout(table, widths)

    headers = [
        labels["stage"],
        labels["time"],
        labels["teacher_activity"],
        labels["student_activity"],
        labels["method"],
    ]
    for index, text in enumerate(headers):
        _set_cell(
            table.cell(0, index), text, bold=True, size=8.8,
            color=WHITE, fill="1F2937", align=WD_ALIGN_PARAGRAPH.CENTER, font=FONT_HEAD,
        )
    _repeat_header(table)

    for row_index, stage in enumerate(stages, start=1):
        row = table.add_row()
        fill = "F8FAFC" if row_index % 2 == 0 else None
        _set_cell(
            row.cells[0],
            f"{row_index}. {stage.get('name', '')}",
            bold=True,
            size=9,
            color=PRIMARY,
            fill=fill,
        )
        _set_cell(
            row.cells[1],
            str(stage.get("time") or ""),
            size=8.8,
            fill=fill,
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )
        _set_cell(row.cells[2], str(stage.get("teacher_activity") or "—"), size=9, fill=fill)
        _set_cell(row.cells[3], str(stage.get("student_activity") or "—"), size=9, fill=fill)
        _set_cell(row.cells[4], str(stage.get("method") or "—"), size=8.8, fill=fill)

    # --------------------------------------------------------------------- terms
    key_terms = content.get("key_terms") or []
    if key_terms:
        _add_heading(doc, f"4. {labels['terms']}")
        table = doc.add_table(rows=1, cols=2)
        table.style = "Table Grid"
        _table_layout(table, [4.6, 13.4])
        _set_cell(
            table.cell(0, 0), labels["term"], bold=True, size=9,
            color=WHITE, fill="1F2937", font=FONT_HEAD,
        )
        _set_cell(
            table.cell(0, 1), labels["definition"], bold=True, size=9,
            color=WHITE, fill="1F2937", font=FONT_HEAD,
        )
        _repeat_header(table)
        for index, item in enumerate(key_terms):
            row = table.add_row()
            fill = "F8FAFC" if index % 2 else None
            _set_cell(
                row.cells[0], str(item.get("term") or ""), bold=True,
                size=9.5, fill=fill,
            )
            _set_cell(row.cells[1], str(item.get("definition") or ""), size=9.5, fill=fill)
        next_section = 5
    else:
        next_section = 4

    # ------------------------------------------------------------------- questions
    quiz = content.get("quiz") or []
    if quiz:
        _add_heading(doc, f"{next_section}. {labels['questions']}")
        for index, item in enumerate(quiz, start=1):
            _add_numbered(doc, index, str(item.get("question") or ""), size=10.5)
            answer = str(item.get("answer") or "").strip()
            if answer:
                paragraph = doc.add_paragraph()
                paragraph.paragraph_format.left_indent = Cm(0.55)
                paragraph.paragraph_format.space_after = Pt(6)
                run = paragraph.add_run(f"{labels['answer']}: {answer}")
                _set_font(run, FONT_BODY, 9.5, italic=True, color=MUTED)
        next_section += 1

    # -------------------------------------------------------------------- homework
    _add_heading(doc, f"{next_section}. {labels['homework']}")
    homework = str(plan.get("homework") or "—")
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    _table_layout(table, [PAGE_WIDTH_CM])
    cell = table.cell(0, 0)
    _set_cell(cell, homework, size=10.5, fill="F1F5F9")
    for paragraph in cell.paragraphs:
        paragraph.paragraph_format.space_before = Pt(4)
        paragraph.paragraph_format.space_after = Pt(4)
        paragraph.paragraph_format.line_spacing = 1.15
    next_section += 1

    # ------------------------------------------------------------------ assessment
    _add_heading(doc, f"{next_section}. {labels['assessment']}")
    _add_paragraph(doc, str(plan.get("assessment") or "—"), size=10.5)
    next_section += 1

    # ------------------------------------------------------------------ reflection
    _add_heading(doc, f"{next_section}. {labels['reflection']}")
    _add_paragraph(doc, str(plan.get("reflection") or "—"), size=10.5, italic=True)
    for _ in range(2):
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(10)
        run = paragraph.add_run("_" * 82)
        _set_font(run, FONT_BODY, 9, color=RGBColor(0xCB, 0xD5, 0xE1))

    doc.add_paragraph()

    # --------------------------------------------------------------------- sign
    sign_table = doc.add_table(rows=1, cols=2)
    _table_layout(sign_table, [10.5, 7.5], borders=False)
    _set_cell(sign_table.cell(0, 0), f"{labels['signature']}: ____________________", size=10)
    _set_cell(
        sign_table.cell(0, 1),
        f"{labels['date']}: {date_str}",
        size=10,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
    )

    # --------------------------------------------------------------------- footer
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(
        f"{labels['generated_by']}  ·  {PAGE_WORD.get(language, 'sahifa')} "
    )
    _set_font(run, FONT_BODY, 8, color=MUTED)
    _add_page_field(paragraph)

    doc.core_properties.title = f"{labels['doc_title']} — {topic}"
    doc.core_properties.author = teacher_name or "Ustoz AI"
    doc.core_properties.subject = subject
    doc.core_properties.keywords = "dars ishlanmasi, Ustoz AI, " + subject
    doc.core_properties.comments = labels["generated_by"]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path
