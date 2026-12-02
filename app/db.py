from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Sequence
from zoneinfo import ZoneInfo

import aiosqlite

from .config import settings

_db: aiosqlite.Connection | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    full_name TEXT,
    school TEXT DEFAULT '',
    language TEXT NOT NULL DEFAULT 'uz',
    is_admin INTEGER NOT NULL DEFAULT 0,
    onboarded INTEGER NOT NULL DEFAULT 0,
    generations INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    last_seen TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    tg_id INTEGER NOT NULL,
    grade INTEGER NOT NULL,
    subject TEXT NOT NULL,
    topic TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'uz',
    slides INTEGER NOT NULL DEFAULT 0,
    ai_images INTEGER NOT NULL DEFAULT 0,
    pptx_path TEXT,
    docx_path TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_materials_tg ON materials(tg_id, id DESC);

CREATE TABLE IF NOT EXISTS usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    day TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_usage_user_day ON usage(user_id, day);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

USER_FIELDS = {"full_name", "school", "language", "onboarded"}


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def local_today() -> str:
    try:
        tz = ZoneInfo(settings.timezone)
    except Exception:
        tz = timezone.utc
    return datetime.now(tz).strftime("%Y-%m-%d")


def _conn() -> aiosqlite.Connection:
    if _db is None:
        raise RuntimeError("Ma'lumotlar bazasi hali ishga tushirilmagan (db.init()).")
    return _db


async def init() -> None:
    global _db
    settings.ensure_dirs()
    _db = await aiosqlite.connect(str(settings.db_path))
    _db.row_factory = aiosqlite.Row
    await _db.execute("PRAGMA journal_mode=WAL")
    await _db.execute("PRAGMA synchronous=NORMAL")
    await _db.execute("PRAGMA foreign_keys=ON")
    await _db.executescript(SCHEMA)
    await _db.commit()


async def close() -> None:
    global _db
    if _db is not None:
        await _db.close()
        _db = None


async def fetchone(sql: str, params: Sequence[Any] = ()) -> aiosqlite.Row | None:
    async with _conn().execute(sql, params) as cursor:
        return await cursor.fetchone()


async def fetchall(sql: str, params: Sequence[Any] = ()) -> list[aiosqlite.Row]:
    async with _conn().execute(sql, params) as cursor:
        return list(await cursor.fetchall())


async def scalar(sql: str, params: Sequence[Any] = ()) -> Any:
    row = await fetchone(sql, params)
    if row is None:
        return None
    return row[0]


async def execute(sql: str, params: Sequence[Any] = ()) -> int:
    cursor = await _conn().execute(sql, params)
    await _conn().commit()
    return cursor.lastrowid or 0


# --------------------------------------------------------------------------- users


async def touch_user(tg_user: Any) -> aiosqlite.Row:
    """Foydalanuvchini topadi yoki yaratadi va oxirgi faollikni yangilaydi."""
    now = utcnow()
    row = await fetchone("SELECT * FROM users WHERE tg_id = ?", (tg_user.id,))
    is_env_admin = tg_user.id in settings.admin_ids

    if row is None:
        total = int(await scalar("SELECT COUNT(*) FROM users") or 0)
        make_admin = is_env_admin or (not settings.admin_ids and total == 0)
        full_name = " ".join(
            part for part in (tg_user.first_name, tg_user.last_name) if part
        ).strip()
        await execute(
            """
            INSERT INTO users (tg_id, username, full_name, language, is_admin,
                               onboarded, created_at, last_seen)
            VALUES (?, ?, ?, 'uz', ?, 0, ?, ?)
            """,
            (tg_user.id, tg_user.username, full_name, int(make_admin), now, now),
        )
        row = await fetchone("SELECT * FROM users WHERE tg_id = ?", (tg_user.id,))
        assert row is not None
        return row

    if is_env_admin and not row["is_admin"]:
        await execute("UPDATE users SET is_admin = 1 WHERE id = ?", (row["id"],))
        row = await fetchone("SELECT * FROM users WHERE id = ?", (row["id"],))
        assert row is not None

    if row["username"] != tg_user.username or row["last_seen"] != now:
        await execute(
            "UPDATE users SET username = ?, last_seen = ? WHERE id = ?",
            (tg_user.username, now, row["id"]),
        )
    return row


async def get_user(tg_id: int) -> aiosqlite.Row | None:
    return await fetchone("SELECT * FROM users WHERE tg_id = ?", (tg_id,))


async def update_user(tg_id: int, **fields: Any) -> None:
    clean = {key: value for key, value in fields.items() if key in USER_FIELDS}
    if not clean:
        return
    assignments = ", ".join(f"{key} = ?" for key in clean)
    await execute(
        f"UPDATE users SET {assignments} WHERE tg_id = ?",
        (*clean.values(), tg_id),
    )


async def is_admin(tg_id: int) -> bool:
    row = await fetchone("SELECT is_admin FROM users WHERE tg_id = ?", (tg_id,))
    return bool(row and row["is_admin"])


async def set_admin(tg_id: int, value: bool) -> bool:
    cursor = await _conn().execute(
        "UPDATE users SET is_admin = ? WHERE tg_id = ?", (int(value), tg_id)
    )
    await _conn().commit()
    return (cursor.rowcount or 0) > 0


async def all_tg_ids() -> list[int]:
    rows = await fetchall("SELECT tg_id FROM users ORDER BY id")
    return [int(row["tg_id"]) for row in rows]


async def recent_users(limit: int = 15) -> list[aiosqlite.Row]:
    return await fetchall(
        """
        SELECT u.*,
               (SELECT COUNT(*) FROM materials m WHERE m.user_id = u.id) AS material_count
        FROM users u
        ORDER BY u.id DESC
        LIMIT ?
        """,
        (limit,),
    )


async def count_users() -> int:
    return int(await scalar("SELECT COUNT(*) FROM users") or 0)


# ----------------------------------------------------------------------- materials


async def create_material(
    *,
    user_id: int,
    tg_id: int,
    grade: int,
    subject: str,
    topic: str,
    language: str,
    slides: int,
    ai_images: bool,
    pptx_path: str,
    docx_path: str,
) -> int:
    return await execute(
        """
        INSERT INTO materials (user_id, tg_id, grade, subject, topic, language,
                               slides, ai_images, pptx_path, docx_path, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            tg_id,
            grade,
            subject,
            topic,
            language,
            slides,
            int(ai_images),
            pptx_path,
            docx_path,
            utcnow(),
        ),
    )


async def get_material(material_id: int) -> aiosqlite.Row | None:
    return await fetchone("SELECT * FROM materials WHERE id = ?", (material_id,))


async def list_materials(tg_id: int, limit: int = 10, offset: int = 0) -> list[aiosqlite.Row]:
    return await fetchall(
        """
        SELECT * FROM materials
        WHERE tg_id = ?
        ORDER BY id DESC
        LIMIT ? OFFSET ?
        """,
        (tg_id, limit, offset),
    )


async def count_materials(tg_id: int) -> int:
    return int(await scalar("SELECT COUNT(*) FROM materials WHERE tg_id = ?", (tg_id,)) or 0)


# --------------------------------------------------------------------------- usage


async def usage_today(user_id: int) -> int:
    return int(
        await scalar(
            "SELECT COUNT(*) FROM usage WHERE user_id = ? AND day = ?",
            (user_id, local_today()),
        )
        or 0
    )


async def record_usage(user_id: int) -> None:
    now = utcnow()
    await execute(
        "INSERT INTO usage (user_id, day, created_at) VALUES (?, ?, ?)",
        (user_id, local_today(), now),
    )
    await execute(
        "UPDATE users SET generations = generations + 1 WHERE id = ?", (user_id,)
    )


async def get_daily_limit() -> int:
    raw = await get_setting("daily_limit")
    if raw:
        try:
            return max(1, min(100, int(raw)))
        except ValueError:
            pass
    return settings.daily_limit


# ------------------------------------------------------------------------ settings


async def get_setting(key: str) -> str | None:
    row = await fetchone("SELECT value FROM settings WHERE key = ?", (key,))
    return str(row["value"]) if row is not None and row["value"] is not None else None


async def get_settings(*keys: str) -> dict[str, str]:
    if not keys:
        return {}
    placeholders = ", ".join("?" for _ in keys)
    rows = await fetchall(
        f"SELECT key, value FROM settings WHERE key IN ({placeholders})", tuple(keys)
    )
    return {row["key"]: str(row["value"]) for row in rows if row["value"] is not None}


async def set_setting(key: str, value: str | None) -> None:
    if value is None:
        await execute("DELETE FROM settings WHERE key = ?", (key,))
        return
    await execute(
        """
        INSERT INTO settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (key, value),
    )


# --------------------------------------------------------------------------- stats


async def stats() -> dict[str, Any]:
    day = local_today()
    week_ago = datetime.now(timezone.utc).timestamp() - 7 * 86400
    top_rows = await fetchall(
        """
        SELECT subject, COUNT(*) AS c
        FROM materials
        GROUP BY subject
        ORDER BY c DESC
        LIMIT 5
        """
    )
    return {
        "users": await count_users(),
        "onboarded": int(
            await scalar("SELECT COUNT(*) FROM users WHERE onboarded = 1") or 0
        ),
        "admins": int(await scalar("SELECT COUNT(*) FROM users WHERE is_admin = 1") or 0),
        "materials": int(await scalar("SELECT COUNT(*) FROM materials") or 0),
        "materials_today": int(
            await scalar("SELECT COUNT(*) FROM usage WHERE day = ?", (day,)) or 0
        ),
        "materials_week": int(
            await scalar(
                "SELECT COUNT(*) FROM materials WHERE created_at >= ?",
                (datetime.fromtimestamp(week_ago, timezone.utc).isoformat(timespec="seconds"),),
            )
            or 0
        ),
        "top_subjects": [(row["subject"], int(row["c"])) for row in top_rows],
    }


async def cleanup_usage(days: int = 120) -> None:
    cutoff = datetime.now(timezone.utc).timestamp() - days * 86400
    iso = datetime.fromtimestamp(cutoff, timezone.utc).isoformat(timespec="seconds")
    await execute("DELETE FROM usage WHERE created_at < ?", (iso,))
