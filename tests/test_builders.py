from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from docx import Document
from PIL import Image
from pptx import Presentation

from app.services.content import normalize_content
from app.services.lesson_plan import build_lesson_plan
from app.services.presentation import build_presentation


def sample_content() -> dict:
    return {
        "lesson_title": "Fotosintez jarayoni",
        "subtitle": "Biologiya · 7-sinf",
        "objectives": {
            "educational": [
                "Fotosintez jarayonining mohiyatini tushuntirish",
                "Yorug'lik va qorong'ilik fazalari farqini aniqlash",
                "Fotosintez tenglamasini yozish",
            ],
            "developing": [
                "Mantiqiy fikrlashni rivojlantirish",
                "Diagramma bilan ishlash ko'nikmasini shakllantirish",
            ],
            "upbringing": [
                "Tabiatga ehtiyotkorona munosabatni tarbiyalash",
            ],
        },
        "key_terms": [
            {"term": "Fotosintez", "definition": "Yorug'lik energiyasi hisobiga organik moddalar sintezi."},
            {"term": "Xlorofill", "definition": "Xloroplastlardagi yashil pigment."},
            {"term": "Stoma", "definition": "Bargdagi gaz almashinuv teshiklari."},
        ],
        "quiz": [
            {"question": "Fotosintez qayerda sodir bo'ladi?", "answer": "Xloroplastlarda."},
            {"question": "Qaysi gaz yutiladi?", "answer": "Karbonat angidrid."},
            {"question": "Yorug'lik fazasida nima hosil bo'ladi?", "answer": "ATP va NADPH."},
        ],
        "slides": [
            {
                "layout": "objectives",
                "title": "Dars maqsadlari",
                "subtitle": "Bugungi darsda nimaga erishamiz",
                "bullets": ["Ta'limiy maqsad", "Rivojlantiruvchi maqsad"],
                "notes": "O'quvchilar bilan maqsadlarni muhokama qiling.",
            },
            {
                "layout": "bullets",
                "title": "Fotosintez nima?",
                "subtitle": "Asosiy tushuncha",
                "bullets": [
                    "Yorug'lik energiyasi organik moddalarga aylanadi",
                    "Jarayon xloroplastlarda kechadi",
                    "Kislorod ajralib chiqadi",
                    "Karbonat angidrid yutiladi",
                    "Suv ishtirok etadi",
                ],
            },
            {
                "layout": "two_columns",
                "title": "Yorug'lik va qorong'ilik fazalari",
                "left_title": "Yorug'lik fazasi",
                "left_bullets": ["Suv parchalanishi", "ATP sintezi", "Kislorod ajralishi"],
                "right_title": "Qorong'ilik fazasi",
                "right_bullets": ["CO2 birikishi", "Glyukoza sintezi", "NADPH sarfi"],
            },
            {
                "layout": "image_text",
                "title": "Barg tuzilishi",
                "subtitle": "Rasm asosida tushuntirish",
                "bullets": ["Epidermis", "Mezofill", "Tomirlar", "Stomalar"],
                "image_caption": "Bargning ko'ndalang kesimi",
            },
            {
                "layout": "activity",
                "title": "Amaliy mashq",
                "bullets": [
                    "Juftliklarda fotosintez tenglamasini tuzing",
                    "Tenglamani daftarga yozing",
                    "Natijani doskada tushuntiring",
                ],
            },
            {
                "layout": "quiz",
                "title": "Savol-javob",
            },
            {
                "layout": "summary",
                "title": "Xulosa",
                "bullets": [
                    "Fotosintez — hayotning energiya manbai",
                    "Jarayon ikki fazada kechadi",
                    "Kislorod atmosferaga ajraladi",
                ],
            },
            {
                "layout": "terms",
                "title": "Asosiy tushunchalar",
            },
            {
                "layout": "homework",
                "title": "Uyga vazifa",
                "bullets": ["Darslikning 42–44-betlarini o'qing", "Fotosintez sxemasini chizing"],
            },
        ],
        "lesson_plan": {
            "lesson_type": "Yangi bilim beruvchi dars",
            "duration_minutes": 45,
            "methods": ["Suhbat", "Tushuntirish", "Amaliy mashq"],
            "equipment": ["Darslik", "Proyektor", "Tarqatma materiallar"],
            "stages": [
                {
                    "name": "Tashkiliy qism",
                    "time": "3 daqiqa",
                    "teacher_activity": "O'quvchilar bilan salomlashish.",
                    "student_activity": "Diqqatni jamlash.",
                    "method": "Suhbat",
                },
                {
                    "name": "Yangi mavzu bayoni",
                    "time": "20 daqiqa",
                    "teacher_activity": "Fotosintez jarayonini tushuntirish.",
                    "student_activity": "Konspekt yozish.",
                    "method": "Tushuntirish",
                },
                {
                    "name": "Mustahkamlash",
                    "time": "12 daqiqa",
                    "teacher_activity": "Savollar berish.",
                    "student_activity": "Javob berish.",
                    "method": "Savol-javob",
                },
                {
                    "name": "Baholash",
                    "time": "5 daqiqa",
                    "teacher_activity": "Natijalarni baholash.",
                    "student_activity": "O'zini baholash.",
                    "method": "Kuzatish",
                },
                {
                    "name": "Uyga vazifa",
                    "time": "5 daqiqa",
                    "teacher_activity": "Vazifani tushuntirish.",
                    "student_activity": "Yozib olish.",
                    "method": "Tushuntirish",
                },
            ],
            "homework": "Darslikning 42–44-betlarini o'qib, fotosintez sxemasini chizing.",
            "assessment": "Og'zaki savol-javob va amaliy topshiriq bo'yicha baholanadi.",
            "reflection": "Bugungi darsda qaysi fikr eng muhim bo'ldi?",
        },
    }


class BuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.content = normalize_content(
            sample_content(),
            {
                "grade": 7,
                "subject": "Biologiya",
                "topic": "Fotosintez jarayoni",
                "language": "uz",
                "slides_count": 9,
            },
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _image(self, name: str = "test.jpg", size=(900, 600)) -> Path:
        path = self.tmp / name
        Image.new("RGB", size, (40, 120, 90)).save(path, "JPEG")
        return path

    def test_slide_count_and_layouts(self) -> None:
        pptx_path = build_presentation(
            content=self.content,
            out_path=self.tmp / "deck.pptx",
            teacher_name="Aziza Karimova",
            school="14-son maktab",
            images=[],
            ai_images={},
            cover_image=None,
            work_dir=self.tmp,
        )
        prs = Presentation(str(pptx_path))
        self.assertEqual(len(prs.slides), len(self.content["slides"]) + 2)
        layouts = {slide["layout"] for slide in self.content["slides"]}
        self.assertTrue(
            {"objectives", "bullets", "two_columns", "image_text", "activity",
             "quiz", "summary", "terms", "homework"} <= layouts
        )

    def test_presentation_with_images(self) -> None:
        image = self._image()
        pptx_path = build_presentation(
            content=self.content,
            out_path=self.tmp / "deck_images.pptx",
            teacher_name="Aziza Karimova",
            school="14-son maktab",
            images=[image, self._image("test2.jpg", (600, 900))],
            ai_images={},
            cover_image=image,
            work_dir=self.tmp,
        )
        prs = Presentation(str(pptx_path))
        self.assertGreaterEqual(len(prs.slides), 3)

    def test_lesson_plan(self) -> None:
        docx_path = build_lesson_plan(
            content=self.content,
            out_path=self.tmp / "plan.docx",
            teacher_name="Aziza Karimova",
            school="14-son maktab",
            date_str="2026-12-01",
        )
        doc = Document(str(docx_path))
        text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
        self.assertIn("FOTOSINTEZ", text.upper())
        self.assertGreaterEqual(len(doc.tables), 4)
        self.assertTrue(doc.core_properties.title)

    def test_all_languages(self) -> None:
        for language in ("ru", "en"):
            content = normalize_content(
                sample_content(),
                {
                    "grade": 8,
                    "subject": "Биология" if language == "ru" else "Biology",
                    "topic": "Фотосинтез" if language == "ru" else "Photosynthesis",
                    "language": language,
                    "slides_count": 9,
                },
            )
            pptx_path = build_presentation(
                content=content,
                out_path=self.tmp / f"deck_{language}.pptx",
                teacher_name="",
                school="",
                images=[],
                ai_images={},
                cover_image=None,
                work_dir=self.tmp,
            )
            docx_path = build_lesson_plan(
                content=content,
                out_path=self.tmp / f"plan_{language}.docx",
                teacher_name="",
                school="",
                date_str="2026-12-01",
            )
            Presentation(str(pptx_path))
            Document(str(docx_path))


if __name__ == "__main__":
    unittest.main()
