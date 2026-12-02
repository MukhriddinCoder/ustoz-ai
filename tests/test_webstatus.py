from __future__ import annotations

import unittest

from aiohttp.test_utils import TestClient, TestServer

from app import webstatus


class WebStatusTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.status = webstatus.Status()
        self.status.bot_username = "ustoz_ai_bot"
        self.status.ai_ready = True
        self.client = TestClient(TestServer(webstatus.build_app(self.status)))
        await self.client.start_server()

    async def asyncTearDown(self) -> None:
        await self.client.close()

    async def test_healthz_returns_ok(self) -> None:
        response = await self.client.get("/healthz")
        self.assertEqual(response.status, 200)
        payload = await response.json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["bot"], "@ustoz_ai_bot")
        self.assertTrue(payload["ai_ready"])
        self.assertGreaterEqual(payload["uptime_seconds"], 0)

    async def test_home_page_shows_bot_is_running(self) -> None:
        response = await self.client.get("/")
        self.assertEqual(response.status, 200)
        self.assertIn("text/html", response.headers["Content-Type"])
        page = await response.text()
        self.assertIn("Bot ishlayapti", page)
        self.assertIn("@ustoz_ai_bot", page)
        self.assertIn("Tayyor", page)

    async def test_health_alias_and_robots(self) -> None:
        response = await self.client.get("/health")
        self.assertEqual(response.status, 200)
        robots = await self.client.get("/robots.txt")
        self.assertEqual(robots.status, 200)
        self.assertIn("Disallow", await robots.text())
