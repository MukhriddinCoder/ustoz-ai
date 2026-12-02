from __future__ import annotations

import logging
import re
import shutil
import time
from pathlib import Path

from PIL import Image, ImageOps

from ..config import settings

log = logging.getLogger(__name__)

_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_SPACES = re.compile(r"\s+")
_WINDOWS_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def safe_filename(text: str, fallback: str = "dars", limit: int = 70) -> str:
    cleaned = _FORBIDDEN.sub(" ", text or "")
    cleaned = cleaned.replace("ʻ", "'").replace("ʼ", "'").replace("‘", "'")
    cleaned = _SPACES.sub(" ", cleaned).strip(" ._-")
    if not cleaned:
        cleaned = fallback
    if cleaned.upper() in _WINDOWS_RESERVED:
        cleaned = f"{cleaned}_dars"
    return cleaned[:limit].strip(" ._-") or fallback


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def normalize_image(src: Path, dst: Path, max_side: int = 1600, quality: int = 88) -> Path:
    """Rasmni EXIF bo'yicha to'g'rilaydi, kichraytiradi va JPEG qilib saqlaydi."""
    ensure_dir(dst.parent)
    with Image.open(src) as image:
        image = ImageOps.exif_transpose(image)
        if image.mode in ("RGBA", "LA") or (
            image.mode == "P" and "transparency" in image.info
        ):
            rgba = image.convert("RGBA")
            background = Image.new("RGB", rgba.size, (255, 255, 255))
            background.paste(rgba, mask=rgba.split()[-1])
            image = background
        else:
            image = image.convert("RGB")
        image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        image.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
    return dst


def vision_bytes(src: Path, max_side: int = 1600, quality: int = 88) -> tuple[bytes, str]:
    """OCR uchun siqilgan JPEG baytlari va MIME turi."""
    import io

    with Image.open(src) as image:
        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")
        image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=quality, optimize=True)
    return buffer.getvalue(), "image/jpeg"


def crop_cover(src: Path, dst: Path, aspect: float, max_width: int = 2200) -> Path:
    """Markazdan kesib, kerakli nisbatga moslaydi (muqova uchun)."""
    ensure_dir(dst.parent)
    with Image.open(src) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        width, height = image.size
        if width / height > aspect:
            new_width = int(height * aspect)
            left = (width - new_width) // 2
            box = (left, 0, left + new_width, height)
        else:
            new_height = int(width / aspect)
            top = (height - new_height) // 2
            box = (0, top, width, top + new_height)
        image = image.crop(box)
        if image.width > max_width:
            ratio = max_width / image.width
            image = image.resize(
                (max_width, int(image.height * ratio)), Image.Resampling.LANCZOS
            )
        image.save(dst, "JPEG", quality=90, optimize=True)
    return dst


def cleanup_tmp(max_age_hours: int = 48) -> None:
    """Eski vaqtinchalik papkalarni tozalaydi."""
    root = settings.tmp_dir
    if not root.exists():
        return
    cutoff = time.time() - max_age_hours * 3600
    for child in list(root.iterdir()):
        try:
            if child.stat().st_mtime < cutoff:
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
        except OSError:
            continue


def remove_tree(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


def mime_is_image(mime_type: str | None) -> bool:
    return bool(mime_type and mime_type.startswith("image/"))


def detect_image_extension(mime_type: str | None, fallback: str = ".jpg") -> str:
    mapping = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }
    return mapping.get((mime_type or "").lower(), fallback)
