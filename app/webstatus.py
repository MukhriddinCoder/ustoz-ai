from __future__ import annotations

import html
import logging
import time
from datetime import datetime, timezone
from string import Template
from zoneinfo import ZoneInfo

from aiohttp import web

from .config import settings

log = logging.getLogger(__name__)


class Status:
    """Botning jonli holati. Startup paytida to'ldiriladi."""

    def __init__(self) -> None:
        self.bot_username: str = ""
        self.bot_id: int | None = None
        self.ai_ready: bool = False
        self.ai_images: bool = False
        self.started_at: float = time.time()


STATUS = Status()
_STATUS_KEY = web.AppKey("status", Status)


_PAGE = Template(
    """<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Ustoz AI — bot ishlayapti</title>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    min-height: 100vh;
    display: grid;
    place-items: center;
    padding: 24px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    color: #e8eef7;
    background:
      radial-gradient(circle at 18% 0%, #1e3a5f 0%, #0b1220 46%, #060a11 100%);
  }
  .card {
    width: min(680px, 100%);
    padding: 40px;
    border-radius: 24px;
    border: 1px solid rgba(120, 170, 255, 0.18);
    background: rgba(16, 26, 43, 0.82);
    box-shadow: 0 30px 80px rgba(0, 0, 0, 0.45);
    backdrop-filter: blur(10px);
  }
  .brand { display: flex; align-items: center; gap: 14px; }
  .logo {
    width: 48px; height: 48px;
    display: grid; place-items: center;
    border-radius: 14px;
    font-size: 22px; font-weight: 800;
    color: #fff;
    background: linear-gradient(135deg, #3b82f6, #8b5cf6);
    box-shadow: 0 10px 30px rgba(59, 130, 246, 0.35);
  }
  .name { font-size: 20px; font-weight: 700; letter-spacing: 0.2px; }
  .muted { margin: 4px 0 0; color: #93a4bd; font-size: 14px; }
  .status {
    display: flex; align-items: flex-start; gap: 16px;
    margin: 34px 0 26px;
    padding: 22px;
    border-radius: 18px;
    border: 1px solid rgba(52, 211, 153, 0.22);
    background: rgba(16, 185, 129, 0.08);
  }
  .dot {
    flex: 0 0 auto;
    width: 12px; height: 12px;
    margin-top: 9px;
    border-radius: 50%;
    background: #34d399;
    box-shadow: 0 0 0 6px rgba(52, 211, 153, 0.14);
    animation: pulse 2s ease-out infinite;
  }
  @keyframes pulse {
    0% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.35); }
    70% { box-shadow: 0 0 0 12px rgba(52, 211, 153, 0); }
    100% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0); }
  }
  h1 { margin: 0; font-size: 28px; line-height: 1.2; }
  .grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }
  .item {
    padding: 14px 16px;
    border-radius: 14px;
    border: 1px solid rgba(120, 170, 255, 0.12);
    background: rgba(255, 255, 255, 0.03);
  }
  .item span { display: block; color: #8fa2bc; font-size: 12px; text-transform: uppercase; letter-spacing: 0.6px; }
  .item b { display: block; margin-top: 6px; font-size: 15px; font-weight: 600; word-break: break-word; }
  .ok { color: #34d399; }
  .warn { color: #fbbf24; }
  .btn {
    display: block;
    margin-top: 24px;
    padding: 15px 20px;
    border-radius: 14px;
    text-align: center;
    text-decoration: none;
    font-size: 16px;
    font-weight: 700;
    color: #fff;
    background: linear-gradient(135deg, #3b82f6, #2563eb);
    box-shadow: 0 12px 30px rgba(37, 99, 235, 0.35);
  }
  .btn:hover { filter: brightness(1.08); }
  .foot { margin: 22px 0 0; text-align: center; color: #7f91aa; font-size: 13px; }
  @media (max-width: 520px) {
    .card { padding: 26px; }
    .grid { grid-template-columns: 1fr; }
    h1 { font-size: 24px; }
  }
</style>
</head>
<body>
<main class="card">
  <div class="brand">
    <div class="logo">U</div>
    <div>
      <div class="name">Ustoz AI</div>
      <p class="muted">O'qituvchilar uchun aqlli yordamchi</p>
    </div>
  </div>

  <div class="status">
    <span class="dot"></span>
    <div>
      <h1>Bot ishlayapti</h1>
      <p class="muted">Telegram bot 24/7 rejimida ishlaydi.</p>
    </div>
  </div>

  <div class="grid">
    <div class="item"><span>Telegram</span><b>$handle</b></div>
    <div class="item"><span>Uptime</span><b>$uptime</b></div>
    <div class="item"><span>Ishga tushgan</span><b>$started</b></div>
    <div class="item"><span>AI holati</span><b class="$ai_class">$ai_text</b></div>
  </div>

  <a class="btn" href="$link" target="_blank" rel="noopener">Telegramda ochish</a>
  <p class="foot">5–11-sinflar uchun prezentatsiya va dars ishlanmalari</p>
</main>
</body>
</html>
"""
)


def _timezone() -> ZoneInfo | timezone:
    try:
        return ZoneInfo(settings.timezone)
    except Exception:
        return timezone.utc


def _uptime_text(seconds: int) -> str:
    days, rem = divmod(max(0, seconds), 86400)
    hours, rem = divmod(rem, 3600)
    minutes, _ = divmod(rem, 60)
    if days:
        return f"{days} kun {hours} soat"
    if hours:
        return f"{hours} soat {minutes} daqiqa"
    return f"{minutes} daqiqa"


def _page(status: Status) -> str:
    username = status.bot_username.strip()
    handle = f"@{html.escape(username)}" if username else "ulanmoqda…"
    link = (
        f"https://t.me/{username}"
        if username
        else (settings.site_url if settings.site_url.startswith("http") else "https://t.me")
    )
    started = datetime.fromtimestamp(status.started_at, _timezone()).strftime(
        "%d.%m.%Y · %H:%M"
    )
    return _PAGE.substitute(
        handle=handle,
        link=html.escape(link, quote=True),
        uptime=_uptime_text(int(time.time() - status.started_at)),
        started=started,
        ai_class="ok" if status.ai_ready else "warn",
        ai_text="Tayyor" if status.ai_ready else "Sozlanmagan",
    )


async def _index(request: web.Request) -> web.Response:
    status: Status = request.app[_STATUS_KEY]
    return web.Response(
        text=_page(status),
        content_type="text/html",
        headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"},
    )


async def _health(request: web.Request) -> web.Response:
    status: Status = request.app[_STATUS_KEY]
    return web.json_response(
        {
            "status": "ok",
            "bot": f"@{status.bot_username}" if status.bot_username else None,
            "ai_ready": status.ai_ready,
            "uptime_seconds": int(time.time() - status.started_at),
        },
        headers={"Cache-Control": "no-store"},
    )


async def _robots(request: web.Request) -> web.Response:
    return web.Response(text="User-agent: *\nDisallow: /\n", content_type="text/plain")


def build_app(status: Status | None = None) -> web.Application:
    app = web.Application()
    app[_STATUS_KEY] = status or STATUS
    app.router.add_get("/", _index)
    app.router.add_get("/healthz", _health)
    app.router.add_get("/health", _health)
    app.router.add_get("/robots.txt", _robots)
    return app


async def start_status_server(status: Status | None = None) -> web.AppRunner:
    runner = web.AppRunner(build_app(status), access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=settings.port)
    await site.start()
    log.info("Status sahifasi: http://0.0.0.0:%s", settings.port)
    return runner


async def stop_status_server(runner: web.AppRunner) -> None:
    try:
        await runner.cleanup()
    except Exception:
        log.exception("Status serverni to'xtatishda xatolik")
