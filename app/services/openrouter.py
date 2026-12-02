from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from PIL import Image

from .. import db
from ..config import settings
from ..texts import LANGUAGE_NAMES, get_fallback_objectives

log = logging.getLogger(__name__)

API_BASE = "https://openrouter.ai/api/v1"
MAX_SOURCE_CHARS = 7000


class AIError(Exception):
    def __init__(self, message: str, *, code: str = "api", status: int | None = None):
        super().__init__(message)
        self.code = code
        self.status = status


@dataclass(slots=True)
class AIConfig:
    api_key: str
    text_model: str
    vision_model: str
    image_model: str
    ai_images: bool
    daily_limit: int

    @property
    def ready(self) -> bool:
        return bool(self.api_key)


_client: httpx.AsyncClient | None = None
_json_mode_unsupported: set[str] = set()


def _http() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            base_url=API_BASE,
            timeout=httpx.Timeout(settings.request_timeout, connect=20.0),
            headers={
                "HTTP-Referer": settings.site_url,
                "X-Title": settings.bot_name,
            },
        )
    return _client


async def close() -> None:
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None


async def load_config() -> AIConfig:
    values = await db.get_settings(
        "openrouter_api_key",
        "text_model",
        "vision_model",
        "image_model",
        "ai_images_enabled",
        "daily_limit",
    )
    api_key = (values.get("openrouter_api_key") or settings.openrouter_api_key).strip()
    text_model = (values.get("text_model") or settings.text_model).strip()
    vision_model = (values.get("vision_model") or text_model).strip()
    image_model = (values.get("image_model") or settings.image_model).strip()

    raw_images = values.get("ai_images_enabled")
    ai_images = settings.ai_images_enabled if raw_images is None else raw_images == "1"

    try:
        daily_limit = int(values.get("daily_limit") or settings.daily_limit)
    except ValueError:
        daily_limit = settings.daily_limit

    return AIConfig(
        api_key=api_key,
        text_model=text_model,
        vision_model=vision_model,
        image_model=image_model,
        ai_images=ai_images,
        daily_limit=max(1, min(100, daily_limit)),
    )


def _status_error(response: httpx.Response) -> AIError:
    detail = ""
    api_code = ""
    try:
        payload = response.json()
        error = payload.get("error") or payload
        if isinstance(error, dict):
            detail = str(error.get("message") or "")
            api_code = str(error.get("code") or "")
        else:
            detail = str(error)
    except Exception:
        detail = response.text[:500]

    lowered = detail.lower()
    if response.status_code == 401:
        code = "auth"
    elif response.status_code == 402:
        code = "credits"
    elif response.status_code == 429:
        code = "rate_limit"
    elif response.status_code == 404 or (
        "model" in lowered
        and ("not found" in lowered or "not a valid" in lowered or "no endpoints" in lowered)
    ):
        code = "model"
    else:
        code = "api"

    log.warning(
        "OpenRouter xatosi: status=%s api_code=%s detail=%s",
        response.status_code,
        api_code,
        detail[:800],
    )
    return AIError(
        detail or f"OpenRouter HTTP {response.status_code}",
        code=code,
        status=response.status_code,
    )


async def _post(payload: dict[str, Any], cfg: AIConfig) -> dict[str, Any]:
    if not cfg.api_key:
        raise AIError("OpenRouter API kaliti kiritilmagan", code="no_key")

    headers = {"Authorization": f"Bearer {cfg.api_key}"}
    last_error: Exception | None = None

    for attempt in range(3):
        try:
            response = await _http().post(
                "/chat/completions",
                json=payload,
                headers=headers,
                timeout=settings.request_timeout,
            )
        except httpx.TimeoutException as exc:
            last_error = exc
            if attempt < 2:
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            raise AIError("AI javobi kutish vaqtidan oshdi", code="timeout") from exc
        except httpx.HTTPError as exc:
            last_error = exc
            if attempt < 2:
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            raise AIError(f"Tarmoq xatosi: {exc}", code="network") from exc

        if response.status_code == 200:
            try:
                data = response.json()
            except ValueError as exc:
                raise AIError("AI noto'g'ri javob qaytardi", code="bad_json") from exc
            if isinstance(data, dict) and data.get("error"):
                error = data["error"]
                message = error.get("message") if isinstance(error, dict) else str(error)
                raise AIError(str(message), code="api")
            usage = data.get("usage") if isinstance(data, dict) else None
            if usage:
                log.info(
                    "OpenRouter: model=%s tokens_in=%s tokens_out=%s",
                    payload.get("model"),
                    usage.get("prompt_tokens"),
                    usage.get("completion_tokens"),
                )
            return data

        if response.status_code == 429 and attempt < 2:
            retry_after = response.headers.get("Retry-After")
            delay = 3.0
            try:
                delay = min(10.0, max(1.0, float(retry_after)))
            except (TypeError, ValueError):
                pass
            await asyncio.sleep(delay)
            continue

        if response.status_code >= 500 and attempt < 2:
            await asyncio.sleep(1.5 * (attempt + 1))
            continue

        raise _status_error(response)

    raise AIError(f"AI so'rovi bajarilmadi: {last_error}", code="network")


def _extract_text(data: dict[str, Any]) -> str:
    choices = data.get("choices") or []
    if not choices:
        raise AIError("AI bo'sh javob qaytardi", code="api")
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text") or ""))
        content = "".join(parts)
    if not content:
        content = message.get("reasoning") or message.get("refusal")
    if not content:
        raise AIError("AI javobida matn topilmadi", code="api")
    return str(content)


def parse_json_response(raw: str) -> dict[str, Any]:
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("JSON topilmadi")
        candidate = text[start : end + 1]
        candidate = re.sub(r",\s*([}\]])", r"\1", candidate)
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON xato: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("JSON obyekt emas")
    return parsed


async def _chat_json(
    *,
    cfg: AIConfig,
    messages: list[dict[str, Any]],
    model: str,
    max_tokens: int,
    temperature: float = 0.65,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    json_mode = model not in _json_mode_unsupported
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    try:
        data = await _post(payload, cfg)
    except AIError as exc:
        if json_mode and exc.status in (400, 404, 422):
            log.info("Model %s JSON rejimini qo'llamadi, oddiy rejimda qayta uriniladi", model)
            _json_mode_unsupported.add(model)
            payload.pop("response_format", None)
            data = await _post(payload, cfg)
        else:
            raise

    raw = _extract_text(data)
    try:
        return parse_json_response(raw)
    except ValueError as exc:
        log.warning("AI JSON xatosi: %s | javob: %s", exc, raw[:500])
        repair_messages = [
            *messages,
            {"role": "assistant", "content": raw[:14000]},
            {
                "role": "user",
                "content": (
                    "Your previous reply was not valid JSON. Return the SAME lesson "
                    "content again as ONE valid JSON object only. No markdown, no "
                    "commentary, no code fences. Escape line breaks inside strings."
                ),
            },
        ]
        data = await _post(
            {
                "model": model,
                "messages": repair_messages,
                "temperature": 0.2,
                "max_tokens": max_tokens,
            },
            cfg,
        )
        raw2 = _extract_text(data)
        try:
            return parse_json_response(raw2)
        except ValueError as exc2:
            log.error("AI JSON tuzatib bo'lmadi: %s | %s", exc2, raw2[:500])
            raise AIError("AI valid JSON qaytara olmadi", code="bad_json") from exc2


# ------------------------------------------------------------------------ prompts

SYSTEM_PROMPT = """You are USTOZ AI, a senior school methodologist and subject teacher in Uzbekistan with 20+ years of classroom experience. You design complete, ready-to-teach lesson kits for grades 5-11 that follow the Uzbek national curriculum and age psychology.

Your output is consumed by software that builds a PPTX presentation and a DOCX lesson plan. You MUST return exactly one valid JSON object and NOTHING else: no markdown fences, no comments, no preamble, no explanation.

QUALITY BAR
- Accuracy first. Use only well-established facts. Never invent dates, names, numbers, formulas or historical events. If uncertain, leave the detail out.
- Match the vocabulary, examples and cognitive load to the given grade.
- Practical, active-learning oriented, connected to students' daily life and Uzbekistan.
- Inclusive, respectful, secular and politically neutral.
- All learner-facing text must be in the language requested by the user. Natural, fluent, academic but clear.
- No emojis, no markdown symbols, no LaTeX, no HTML.
- Bullets: 6-16 words, specific and non-repetitive. No bullet should be a full paragraph.
- Avoid generic filler such as "This topic is important". Every bullet must teach something concrete.

JSON SCHEMA
{
  "lesson_title": "string, max 70 characters, catchy but academic",
  "subtitle": "string, max 110 characters, one clear sentence",
  "objectives": {
    "educational": ["3-4 concrete learning outcomes"],
    "developing": ["2-3 thinking/skill outcomes"],
    "upbringing": ["2-3 value/attitude outcomes"]
  },
  "key_terms": [
    {"term": "string", "definition": "string, 1-2 short sentences"}
  ],
  "quiz": [
    {"question": "string", "answer": "string, concise"}
  ],
  "slides": [
    {
      "layout": "objectives|bullets|two_columns|image_text|activity|quiz|summary|homework|terms",
      "title": "string, max 65 characters",
      "subtitle": "optional string, max 100 characters",
      "bullets": ["3-6 items where the layout needs them"],
      "left_title": "optional, for two_columns",
      "left_bullets": ["2-4 items"],
      "right_title": "optional, for two_columns",
      "right_bullets": ["2-4 items"],
      "image_caption": "optional, what the picture should show",
      "notes": "1-3 sentences of practical guidance for the teacher, not shown on the slide"
    }
  ],
  "lesson_plan": {
    "lesson_type": "string",
    "duration_minutes": 45,
    "methods": ["3-6 methods"],
    "equipment": ["3-6 items"],
    "stages": [
      {
        "name": "string",
        "time": "string with minutes",
        "teacher_activity": "string, concrete actions",
        "student_activity": "string, concrete actions",
        "method": "string"
      }
    ],
    "homework": "string, clear and doable",
    "assessment": "string, how learning is checked",
    "reflection": "string, one reflection prompt for students"
  }
}

STRUCTURE RULES
- "slides" MUST contain exactly the requested number of objects.
- The FIRST slide MUST use layout "objectives". Put 3-4 learner-friendly goals in its bullets; the app will also display the three objective groups.
- Include at least one "activity" slide with numbered, concrete steps (pair work, group work, experiment or exercise).
- Include exactly one "quiz" slide. The app shows the 4 quiz items on it.
- Include at least one "summary" slide. The LAST slide MUST use layout "homework".
- Use "image_text" for 1-2 slides where a visual genuinely helps and write a concrete image_caption. Never write "see the picture above".
- Use "two_columns" for comparison, causes/effects or pros/cons.
- Include a "terms" slide when key terms need explanation (3-6 terms).
- Vary layouts; never use the same layout more than twice in a row.
- The whole lesson fits one 45-minute period.
- "lesson_plan.stages" must cover: organizational moment, checking prior knowledge/homework, motivation, explanation of new material, practice/consolidation, assessment, reflection and homework. 6-8 stages whose times add up to about 45 minutes.
- For exact sciences, include formulas, units and worked examples in plain text (H2O, v = s/t, x^2). No LaTeX.
- For languages, include example sentences and a short practice task.
- For history and literature, include dates and names only when you are certain.
- The content must be coherent: slides build on each other and match the lesson plan.
"""

VISION_PROMPT = """You are a precise OCR and curriculum assistant for Uzbek schools. The image is a photo of a textbook page, worksheet, notebook or a written lesson topic.

Return ONLY one valid JSON object with this shape:
{
  "topic": "concise lesson topic, max 90 characters, in the language of the image",
  "subject": "school subject if identifiable, else empty string",
  "grade": 7,
  "summary": "2-3 sentence summary of what the page teaches",
  "key_points": ["3-5 key facts or concepts from the page"],
  "text": "clean transcript or faithful description of the useful content, max 4000 characters"
}

Rules:
- Do not invent content that is not present in the image.
- If the image contains several topics, choose the main one as "topic" but keep the others in "text".
- If the grade is not visible, use null.
- If the image is not educational (a selfie, landscape, meme), return topic "" and an empty summary.
- Read Uzbek Latin and Cyrillic, Russian and English text accurately. Preserve formulas and numbers.
"""


def _lesson_user_prompt(
    *,
    grade: int,
    subject: str,
    topic: str,
    language: str,
    slides_count: int,
    source_text: str,
    teacher_name: str,
    school: str,
) -> str:
    language_name = LANGUAGE_NAMES.get(language, LANGUAGE_NAMES["uz"])
    parts = [
        f"Create a complete lesson kit in {language_name}.",
        f"Grade: {grade}.",
        f"Subject: {subject}.",
        f"Topic: {topic}.",
        f"Number of slide objects in the slides array: exactly {slides_count}.",
        "The lesson must last one 45-minute period.",
    ]
    if teacher_name:
        parts.append(f"Teacher (for context only): {teacher_name}.")
    if school:
        parts.append(f"School (for context only): {school}.")
    if source_text:
        parts.append(
            "Base the lesson on this textbook excerpt / source material. "
            "Do not contradict it:\n" + source_text[:MAX_SOURCE_CHARS]
        )
    parts.append(
        "Return ONLY the JSON object. All learner-facing content must be in "
        f"{language_name}. Make it genuinely useful for a real classroom."
    )
    return "\n\n".join(parts)


async def generate_lesson(
    *,
    grade: int,
    subject: str,
    topic: str,
    language: str,
    slides_count: int,
    source_text: str = "",
    teacher_name: str = "",
    school: str = "",
) -> dict[str, Any]:
    cfg = await load_config()
    if not cfg.ready:
        raise AIError("OpenRouter API kaliti kiritilmagan", code="no_key")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": _lesson_user_prompt(
                grade=grade,
                subject=subject,
                topic=topic,
                language=language,
                slides_count=slides_count,
                source_text=source_text,
                teacher_name=teacher_name,
                school=school,
            ),
        },
    ]
    max_tokens = min(16000, 3200 + slides_count * 420)
    data = await _chat_json(
        cfg=cfg,
        messages=messages,
        model=cfg.text_model,
        max_tokens=max_tokens,
        temperature=0.65,
    )
    if not isinstance(data.get("slides"), list) or not data["slides"]:
        log.error("AI javobida slides yo'q: keys=%s", list(data.keys()))
        raise AIError("AI slaydlar ro'yxatini qaytarmadi", code="content")
    return data


async def extract_topic(
    *,
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    caption: str = "",
) -> dict[str, Any]:
    cfg = await load_config()
    if not cfg.ready:
        raise AIError("OpenRouter API kaliti kiritilmagan", code="no_key")

    encoded = base64.b64encode(image_bytes).decode("ascii")
    prompt = VISION_PROMPT
    if caption:
        prompt += f"\n\nThe user attached this caption: {caption[:400]}"
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime_type};base64,{encoded}"},
                },
            ],
        }
    ]
    data = await _chat_json(
        cfg=cfg,
        messages=messages,
        model=cfg.vision_model,
        max_tokens=2600,
        temperature=0.15,
    )
    if not str(data.get("topic") or "").strip() and not str(data.get("text") or "").strip():
        raise AIError("Rasmda mavzu topilmadi", code="content")
    return data


async def generate_illustration(cfg: AIConfig, prompt: str, destination: Path) -> Path | None:
    """OpenRouter image modeli orqali bitta illyustratsiya yaratadi."""
    if not cfg.image_model:
        return None
    payload = {
        "model": cfg.image_model,
        "messages": [
            {
                "role": "user",
                "content": (
                    "Create a clean educational flat vector illustration for a school "
                    "presentation. No text, no letters, no logos, no watermark. "
                    "Bright friendly colors, simple shapes, wide 16:9 composition.\n\n"
                    + prompt
                ),
            }
        ],
        "modalities": ["image", "text"],
    }
    try:
        data = await _post(payload, cfg)
    except AIError as exc:
        log.warning("Illyustratsiya yaratilmadi (%s): %s", exc.code, exc)
        return None

    url = _extract_image_url(data)
    if not url:
        log.warning("Rasm modeli javobida rasm topilmadi")
        return None

    try:
        if url.startswith("data:"):
            _, encoded = url.split(",", 1)
            raw = base64.b64decode(encoded)
        else:
            response = await _http().get(url, timeout=90)
            response.raise_for_status()
            raw = response.content
        with Image.open(io.BytesIO(raw)) as image:
            image.verify()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
        return destination
    except Exception:
        log.exception("AI rasmini saqlashda xatolik")
        return None


def _extract_image_url(data: dict[str, Any]) -> str | None:
    choices = data.get("choices") or []
    if not choices:
        return None
    message = choices[0].get("message") or {}
    images = message.get("images") or []
    if images and isinstance(images, list):
        first = images[0]
        if isinstance(first, dict):
            image_url = first.get("image_url") or {}
            if isinstance(image_url, dict) and image_url.get("url"):
                return str(image_url["url"])
            if first.get("url"):
                return str(first["url"])
    content = message.get("content")
    if isinstance(content, list):
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") in {"image_url", "output_image", "image"}:
                image_url = part.get("image_url") or {}
                if isinstance(image_url, dict) and image_url.get("url"):
                    return str(image_url["url"])
                if part.get("url"):
                    return str(part["url"])
    return None


async def check_key(cfg: AIConfig | None = None) -> dict[str, Any]:
    cfg = cfg or await load_config()
    if not cfg.api_key:
        raise AIError("OpenRouter API kaliti kiritilmagan", code="no_key")
    headers = {"Authorization": f"Bearer {cfg.api_key}"}
    try:
        response = await _http().get("/key", headers=headers, timeout=30)
    except httpx.HTTPError as exc:
        raise AIError(f"Tarmoq xatosi: {exc}", code="network") from exc
    if response.status_code != 200:
        raise _status_error(response)
    payload = response.json()
    return payload.get("data") or {}
