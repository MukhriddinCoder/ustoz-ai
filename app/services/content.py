from __future__ import annotations

import re
from typing import Any

from ..texts import (
    get_default_stages,
    get_fallback_objectives,
    get_slide_labels,
)

ALLOWED_LAYOUTS = {
    "objectives",
    "bullets",
    "two_columns",
    "image_text",
    "activity",
    "quiz",
    "summary",
    "homework",
    "terms",
}

LAYOUT_ALIASES = {
    "title": "bullets",
    "content": "bullets",
    "text": "bullets",
    "list": "bullets",
    "vocabulary": "terms",
    "definitions": "terms",
    "questions": "quiz",
    "practice": "activity",
    "exercise": "activity",
    "conclusion": "summary",
    "results": "summary",
    "home": "homework",
    "two-column": "two_columns",
    "two_columns": "two_columns",
    "image": "image_text",
    "picture": "image_text",
}

TRIM_PRIORITY = {
    "bullets": 0,
    "two_columns": 1,
    "image_text": 2,
    "terms": 3,
    "activity": 4,
    "summary": 5,
    "quiz": 6,
}

DEFAULT_LESSON_TYPE = {
    "uz": "Yangi bilim beruvchi dars",
    "ru": "Урок изучения нового материала",
    "en": "New material lesson",
}
DEFAULT_METHODS = {
    "uz": ["Suhbat", "Tushuntirish", "Amaliy mashq", "Guruh ishi"],
    "ru": ["Беседа", "Объяснение", "Практическая работа", "Групповая работа"],
    "en": ["Discussion", "Explanation", "Practice", "Group work"],
}
DEFAULT_EQUIPMENT = {
    "uz": ["Darslik", "Doska", "Proyektor", "Tarqatma materiallar"],
    "ru": ["Учебник", "Доска", "Проектор", "Раздаточные материалы"],
    "en": ["Textbook", "Whiteboard", "Projector", "Handouts"],
}
DEFAULT_HOMEWORK = {
    "uz": "{topic} mavzusini o'qib, mavzu bo'yicha 3 ta savol tuzing va javob yozing.",
    "ru": "Прочитайте тему «{topic}», составьте 3 вопроса и ответьте на них.",
    "en": "Read the topic \"{topic}\", write 3 questions and answer them.",
}
DEFAULT_ASSESSMENT = {
    "uz": "Og'zaki savol-javob, kuzatish va amaliy topshiriq natijasi bo'yicha baholanadi.",
    "ru": "Оценивание через устный опрос, наблюдение и результат практического задания.",
    "en": "Assessed through oral questioning, observation and the practical task result.",
}
DEFAULT_REFLECTION = {
    "uz": "Bugungi darsda qaysi fikr siz uchun eng muhim bo'ldi? Nima hali tushunarsiz?",
    "ru": "Какая мысль сегодня была самой важной? Что осталось непонятным?",
    "en": "Which idea mattered most today? What is still unclear?",
}
DEFAULT_ACTIVITY = {
    "uz": [
        "Juftliklarda mavzuga oid 3 ta misol tuzing",
        "Yechimni sherigingizga tushuntiring",
        "Natijalarni guruh bilan solishtiring",
    ],
    "ru": [
        "Составьте 3 примера по теме в парах",
        "Объясните решение партнёру",
        "Сравните результаты с группой",
    ],
    "en": [
        "Create 3 examples on the topic in pairs",
        "Explain your solution to a partner",
        "Compare results with the group",
    ],
}


def clean_text(value: Any, limit: int = 400) -> str:
    if value is None:
        return ""
    text = str(value)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = text.replace("\u00a0", " ")
    text = re.sub(r"^\s*#{1,6}\s*", "", text)
    text = re.sub(r"^\s*(?:[-•*—–]|\d+[.)])\s*", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s*\n\s*", " ", text)
    text = text.strip(" \t\r\n;,")
    if len(text) > limit:
        text = text[: max(0, limit - 1)].rstrip() + "…"
    return text


def as_list(value: Any, *, max_items: int = 6, item_limit: int = 220) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        raw_items = re.split(r"\n+|(?:^|\s)[•]\s*", value)
    elif isinstance(value, (list, tuple)):
        raw_items = list(value)
    else:
        raw_items = [value]

    result: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        if isinstance(item, dict):
            item = item.get("text") or item.get("title") or item.get("value")
        text = clean_text(item, item_limit)
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(text)
        if len(result) >= max_items:
            break
    return result


def _terms(value: Any, limit: int = 6) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in value:
        if isinstance(item, dict):
            term = clean_text(item.get("term") or item.get("name"), 80)
            definition = clean_text(
                item.get("definition") or item.get("description") or item.get("text"), 320
            )
        elif isinstance(item, str):
            if "—" in item:
                term, definition = item.split("—", 1)
            elif " - " in item:
                term, definition = item.split(" - ", 1)
            else:
                term, definition = item, ""
            term = clean_text(term, 80)
            definition = clean_text(definition, 320)
        else:
            continue
        if not term or term.casefold() in seen:
            continue
        seen.add(term.casefold())
        result.append({"term": term, "definition": definition})
        if len(result) >= limit:
            break
    return result


def _quiz(value: Any, limit: int = 4) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    result: list[dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        question = clean_text(item.get("question") or item.get("q"), 280)
        answer = clean_text(item.get("answer") or item.get("a"), 320)
        if question:
            result.append({"question": question, "answer": answer or "—"})
        if len(result) >= limit:
            break
    return result


def _objectives(value: Any, language: str) -> dict[str, list[str]]:
    fallback = get_fallback_objectives(language)
    if not isinstance(value, dict):
        return fallback

    result: dict[str, list[str]] = {}
    for key in ("educational", "developing", "upbringing"):
        items = as_list(value.get(key), max_items=4, item_limit=180)
        result[key] = items or fallback[key]
    return result


def _normalize_slide(raw: Any, index: int, ctx: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    labels = get_slide_labels(ctx["language"])
    subject = ctx["subject"]
    topic = ctx["topic"]

    layout = str(raw.get("layout") or "bullets").strip().lower().replace(" ", "_")
    layout = LAYOUT_ALIASES.get(layout, layout)
    if layout not in ALLOWED_LAYOUTS:
        layout = "bullets"

    title = clean_text(raw.get("title") or raw.get("heading"), 120)
    if not title:
        title = {
            "objectives": labels["objectives"],
            "terms": labels["terms"],
            "quiz": labels["quiz"],
            "summary": labels["summary"],
            "homework": labels["homework"],
            "activity": labels["activity"],
        }.get(layout, f"{subject}: {topic}")

    bullets = as_list(raw.get("bullets") or raw.get("items"), max_items=6)
    left_bullets = as_list(raw.get("left_bullets") or raw.get("left"), max_items=4)
    right_bullets = as_list(raw.get("right_bullets") or raw.get("right"), max_items=4)

    if layout == "two_columns" and (not left_bullets or not right_bullets):
        combined = bullets + left_bullets + right_bullets
        if combined:
            layout = "bullets"
            bullets = combined[:6]
        else:
            layout = "bullets"

    if layout == "terms" and not ctx.get("key_terms"):
        layout = "bullets"
    if layout == "quiz" and not ctx.get("quiz"):
        layout = "bullets"

    if layout in {"bullets", "activity", "summary", "homework", "image_text"} and not bullets:
        if layout == "activity":
            bullets = DEFAULT_ACTIVITY.get(ctx["language"], DEFAULT_ACTIVITY["uz"])[:4]
        elif layout == "homework" and ctx["plan_homework"]:
            bullets = [ctx["plan_homework"]]
        elif layout == "summary":
            bullets = list(ctx["objectives"]["educational"][:4])
        else:
            return None

    return {
        "layout": layout,
        "title": title,
        "subtitle": clean_text(raw.get("subtitle"), 140),
        "bullets": bullets,
        "left_title": clean_text(raw.get("left_title"), 80),
        "left_bullets": left_bullets,
        "right_title": clean_text(raw.get("right_title"), 80),
        "right_bullets": right_bullets,
        "image_caption": clean_text(
            raw.get("image_caption") or raw.get("caption") or raw.get("image"), 160
        ),
        "notes": clean_text(raw.get("notes") or raw.get("teacher_note"), 700),
        "index": index,
    }


def _stage_defaults(language: str) -> list[dict[str, str]]:
    return [
        {
            "name": name,
            "time": time,
            "teacher_activity": "",
            "student_activity": "",
            "method": "",
        }
        for name, time in get_default_stages(language)
    ]


def _normalize_plan(raw: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    language = ctx["language"]
    plan = raw if isinstance(raw, dict) else {}
    defaults = _stage_defaults(language)
    raw_stages = plan.get("stages")
    stages: list[dict[str, str]] = []
    if isinstance(raw_stages, list):
        for item in raw_stages:
            if not isinstance(item, dict):
                continue
            name = clean_text(item.get("name") or item.get("stage"), 100)
            if not name:
                continue
            stages.append(
                {
                    "name": name,
                    "time": clean_text(item.get("time") or item.get("duration"), 40),
                    "teacher_activity": clean_text(
                        item.get("teacher_activity") or item.get("teacher"), 600
                    ),
                    "student_activity": clean_text(
                        item.get("student_activity") or item.get("student"), 600
                    ),
                    "method": clean_text(item.get("method"), 160),
                }
            )
    if len(stages) < 5:
        existing_names = {stage["name"].casefold() for stage in stages}
        for default in defaults:
            if default["name"].casefold() in existing_names:
                continue
            stages.append(dict(default))
            if len(stages) >= 7:
                break
    for stage in stages:
        if not stage["time"]:
            stage["time"] = "5 " + {"uz": "daqiqa", "ru": "минут", "en": "minutes"}[language]

    homework = clean_text(plan.get("homework"), 700) or DEFAULT_HOMEWORK[language].format(
        topic=ctx["topic"]
    )
    duration = plan.get("duration_minutes")
    try:
        duration_int = int(duration)
    except (TypeError, ValueError):
        duration_int = 45
    if duration_int < 20 or duration_int > 120:
        duration_int = 45

    return {
        "lesson_type": clean_text(plan.get("lesson_type"), 120)
        or DEFAULT_LESSON_TYPE[language],
        "duration_minutes": duration_int,
        "methods": as_list(plan.get("methods"), max_items=6, item_limit=100)
        or DEFAULT_METHODS[language],
        "equipment": as_list(plan.get("equipment"), max_items=6, item_limit=100)
        or DEFAULT_EQUIPMENT[language],
        "stages": stages[:8],
        "homework": homework,
        "assessment": clean_text(plan.get("assessment"), 700)
        or DEFAULT_ASSESSMENT[language],
        "reflection": clean_text(plan.get("reflection"), 500)
        or DEFAULT_REFLECTION[language],
    }


def _ensure_mandatory(slides: list[dict[str, Any]], ctx: dict[str, Any]) -> list[dict[str, Any]]:
    labels = get_slide_labels(ctx["language"])
    count = ctx["slides_count"]

    objective_index = next(
        (i for i, slide in enumerate(slides) if slide["layout"] == "objectives"), None
    )
    if objective_index is None:
        slides.insert(
            0,
            {
                "layout": "objectives",
                "title": labels["objectives"],
                "subtitle": "",
                "bullets": ctx["objectives"]["educational"][:4],
                "left_title": "",
                "left_bullets": [],
                "right_title": "",
                "right_bullets": [],
                "image_caption": "",
                "notes": "",
                "index": 0,
            },
        )
    elif objective_index != 0:
        slides.insert(0, slides.pop(objective_index))

    homework_index = next(
        (i for i, slide in enumerate(slides) if slide["layout"] == "homework"), None
    )
    if homework_index is None:
        slides.append(
            {
                "layout": "homework",
                "title": labels["homework"],
                "subtitle": "",
                "bullets": as_list(ctx["plan_homework"], max_items=4),
                "left_title": "",
                "left_bullets": [],
                "right_title": "",
                "right_bullets": [],
                "image_caption": "",
                "notes": "",
                "index": 0,
            }
        )
    elif homework_index != len(slides) - 1:
        slides.append(slides.pop(homework_index))

    def insert_before_homework(slide: dict[str, Any]) -> None:
        slides.insert(max(1, len(slides) - 1), slide)

    while len(slides) < count:
        layouts = {slide["layout"] for slide in slides}
        if ctx["quiz"] and "quiz" not in layouts:
            insert_before_homework(
                {
                    "layout": "quiz",
                    "title": labels["quiz"],
                    "subtitle": "",
                    "bullets": [],
                    "left_title": "",
                    "left_bullets": [],
                    "right_title": "",
                    "right_bullets": [],
                    "image_caption": "",
                    "notes": "",
                    "index": 0,
                }
            )
            continue
        if ctx["key_terms"] and "terms" not in layouts:
            insert_before_homework(
                {
                    "layout": "terms",
                    "title": labels["terms"],
                    "subtitle": "",
                    "bullets": [],
                    "left_title": "",
                    "left_bullets": [],
                    "right_title": "",
                    "right_bullets": [],
                    "image_caption": "",
                    "notes": "",
                    "index": 0,
                }
            )
            continue
        if "summary" not in layouts:
            summary_bullets = list(ctx["objectives"]["educational"][:4])
            insert_before_homework(
                {
                    "layout": "summary",
                    "title": labels["summary"],
                    "subtitle": "",
                    "bullets": summary_bullets,
                    "left_title": "",
                    "left_bullets": [],
                    "right_title": "",
                    "right_bullets": [],
                    "image_caption": "",
                    "notes": "",
                    "index": 0,
                }
            )
            continue
        if "activity" not in layouts:
            insert_before_homework(
                {
                    "layout": "activity",
                    "title": labels["activity"],
                    "subtitle": "",
                    "bullets": DEFAULT_ACTIVITY.get(ctx["language"], DEFAULT_ACTIVITY["uz"]),
                    "left_title": "",
                    "left_bullets": [],
                    "right_title": "",
                    "right_bullets": [],
                    "image_caption": "",
                    "notes": "",
                    "index": 0,
                }
            )
            continue
        break

    while len(slides) > count:
        candidates = [
            (TRIM_PRIORITY.get(slide["layout"], 9), i)
            for i, slide in enumerate(slides)
            if 0 < i < len(slides) - 1
        ]
        if not candidates:
            break
        _, remove_index = min(candidates)
        slides.pop(remove_index)

    for position, slide in enumerate(slides):
        slide["index"] = position
    return slides


def normalize_content(raw: dict[str, Any], ctx_raw: dict[str, Any]) -> dict[str, Any]:
    language = ctx_raw.get("language", "uz")
    if language not in {"uz", "ru", "en"}:
        language = "uz"
    grade = int(ctx_raw.get("grade", 7))
    subject = clean_text(ctx_raw.get("subject"), 80) or "Fan"
    topic = clean_text(ctx_raw.get("topic"), 200) or "Dars mavzusi"
    slides_count = max(4, min(20, int(ctx_raw.get("slides_count", 10))))

    objectives = _objectives(raw.get("objectives"), language)
    key_terms = _terms(raw.get("key_terms"), limit=6)
    quiz = _quiz(raw.get("quiz"), limit=4)

    plan = _normalize_plan(raw.get("lesson_plan"), {
        "language": language,
        "topic": topic,
    })

    ctx: dict[str, Any] = {
        "language": language,
        "grade": grade,
        "subject": subject,
        "topic": topic,
        "slides_count": slides_count,
        "objectives": objectives,
        "key_terms": key_terms,
        "quiz": quiz,
        "plan_homework": plan["homework"],
    }

    raw_slides = raw.get("slides")
    slides: list[dict[str, Any]] = []
    if isinstance(raw_slides, list):
        for index, item in enumerate(raw_slides):
            slide = _normalize_slide(item, index, ctx)
            if slide is not None:
                slides.append(slide)
    if not slides:
        raise ValueError("AI slaydlar ro'yxatini bo'sh qaytardi")

    slides = _ensure_mandatory(slides, ctx)

    title = clean_text(raw.get("lesson_title"), 100) or topic
    subtitle = clean_text(raw.get("subtitle"), 140)
    if not subtitle:
        subtitle = {
            "uz": f"{subject} · {grade}-sinf",
            "ru": f"{subject} · {grade} класс",
            "en": f"{subject} · Grade {grade}",
        }[language]

    return {
        "lesson_title": title,
        "subtitle": subtitle,
        "grade": grade,
        "subject": subject,
        "topic": topic,
        "language": language,
        "objectives": objectives,
        "key_terms": key_terms,
        "quiz": quiz,
        "slides": slides,
        "lesson_plan": plan,
        "slides_count": len(slides),
    }
