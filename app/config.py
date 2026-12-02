from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _str(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return value.strip() if value else default


def _int(name: str, default: int) -> int:
    raw = _str(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _bool(name: str, default: bool = False) -> bool:
    raw = _str(name).lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on", "ha", "yoqilgan"}


def _ids(name: str) -> tuple[int, ...]:
    raw = _str(name)
    result: list[int] = []
    for chunk in raw.replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            result.append(int(chunk))
        except ValueError:
            continue
    return tuple(result)


@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    openrouter_api_key: str
    text_model: str
    vision_model: str
    image_model: str
    ai_images_enabled: bool
    admin_ids: tuple[int, ...]
    daily_limit: int
    max_images: int
    request_timeout: float
    bot_name: str
    site_url: str
    timezone: str
    log_level: str
    port: int
    base_dir: Path
    data_dir: Path
    output_dir: Path
    tmp_dir: Path
    db_path: Path
    log_path: Path

    def ensure_dirs(self) -> None:
        for directory in (self.data_dir, self.output_dir, self.tmp_dir):
            directory.mkdir(parents=True, exist_ok=True)


_settings = Settings(
    bot_token=_str("BOT_TOKEN"),
    openrouter_api_key=_str("OPENROUTER_API_KEY"),
    text_model=_str("OPENROUTER_TEXT_MODEL", "google/gemini-3.5-flash"),
    vision_model=_str("OPENROUTER_VISION_MODEL", "google/gemini-3.5-flash"),
    image_model=_str("OPENROUTER_IMAGE_MODEL", "google/gemini-3.1-flash-image"),
    ai_images_enabled=_bool("AI_IMAGES_ENABLED", False),
    admin_ids=_ids("ADMIN_IDS"),
    daily_limit=max(1, _int("DAILY_LIMIT", 5)),
    max_images=max(1, min(10, _int("MAX_IMAGES", 6))),
    request_timeout=float(max(30, _int("REQUEST_TIMEOUT", 240))),
    bot_name=_str("BOT_NAME", "Ustoz AI"),
    site_url=_str("SITE_URL", "https://t.me/ustoz_ai"),
    timezone=_str("TIMEZONE", "Asia/Tashkent"),
    log_level=_str("LOG_LEVEL", "INFO").upper(),
    port=max(1, min(65535, _int("PORT", 10000))),
    base_dir=BASE_DIR,
    data_dir=BASE_DIR / "data",
    output_dir=BASE_DIR / "data" / "output",
    tmp_dir=BASE_DIR / "data" / "tmp",
    db_path=BASE_DIR / "data" / "ustoz.db",
    log_path=BASE_DIR / "data" / "bot.log",
)

settings = _settings
