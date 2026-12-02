from __future__ import annotations

import dataclasses
import tempfile
import unittest
from pathlib import Path

from aiogram.test import BotTestEnvironment, default_blueprint

import bot
from app import db
from app.config import settings


class HandlerFlowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old_db_settings = db.settings
        db.settings = dataclasses.replace(
            settings,
            db_path=Path(self._tmp.name) / "test.db",
        )
        await db.init()

        self.blueprint = default_blueprint()
        self.user_spec = self.blueprint.users[0]
        self.env = BotTestEnvironment(
            blueprint=self.blueprint,
            dispatcher=bot.build_dispatcher(),
        )
        await self.env.__aenter__()
        self.alice = self.env.user(self.user_spec.id)

    async def asyncTearDown(self) -> None:
        await self.env.dispose()
        await db.close()
        db.settings = self._old_db_settings
        self._tmp.cleanup()

    def bot_texts(self) -> list[str]:
        texts: list[str] = []
        for message in self.env.chat(self.user_spec.id).messages:
            if message.from_user is not None and message.from_user.is_bot:
                if message.text:
                    texts.append(message.text)
        return texts

    def last_text(self) -> str:
        return self.bot_texts()[-1]

    async def onboard(self) -> None:
        await self.alice.send("/start")
        self.assertIn("Assalomu alaykum", self.last_text())
        await self.alice.send("Aziza Karimova")
        self.assertIn("maktabingiz", self.last_text().lower())
        await self.alice.send("14-son maktab")
        self.assertIn("Rahmat", self.last_text())

    async def test_onboarding_quick_flow_and_admin(self) -> None:
        await self.onboard()

        row = await db.get_user(self.user_spec.id)
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row["full_name"], "Aziza Karimova")
        self.assertEqual(row["school"], "14-son maktab")
        self.assertEqual(row["onboarded"], 1)
        self.assertEqual(row["is_admin"], 1)

        await self.alice.send("Fotosintez jarayoni")
        self.assertIn("Qaysi sinf", self.last_text())

        await self.alice.click("g:7")
        self.assertIn("Qaysi fan", self.last_text())

        await self.alice.click("s:3")  # Biologiya
        self.assertIn("slayd", self.last_text().lower())

        await self.alice.click("n:10")
        self.assertIn("tilda", self.last_text().lower())

        await self.alice.click("l:uz")
        self.assertIn("Rasmlar", self.last_text())

        await self.alice.click("i:skip")
        self.assertIn("Hammasi tayyor", self.last_text())

        await self.alice.send("/cancel")
        self.assertIn("bekor qilindi", self.last_text().lower())

        await self.alice.send("/admin")
        self.assertIn("Admin panel", self.last_text())

        await self.alice.click("a:ai")
        await self.alice.click("a:model")
        await self.alice.click("a:m:flash")
        self.assertEqual(
            await db.get_setting("text_model"),
            "google/gemini-3.5-flash",
        )

        await self.alice.click("a:imgmodel")
        await self.alice.send("google/gemini-3.1-flash-image")
        self.assertEqual(
            await db.get_setting("image_model"),
            "google/gemini-3.1-flash-image",
        )

        await self.alice.click("a:limit")
        await self.alice.send("3")
        self.assertEqual(await db.get_daily_limit(), 3)

        self.env.assert_updates_handled()

    async def test_new_lesson_custom_subject_and_cancel(self) -> None:
        await self.onboard()

        await self.alice.send("/new")
        self.assertIn("Qaysi sinf", self.last_text())

        await self.alice.click("g:9")
        await self.alice.click("s:c")
        self.assertIn("Fan nomini yozing", self.last_text())

        await self.alice.send("Astronomiya")
        self.assertIn("mavzusini yozing", self.last_text().lower())

        await self.alice.send("Quyosh tizimi")
        self.assertIn("slayd", self.last_text().lower())

        await self.alice.click("n:8")
        await self.alice.click("l:ru")
        await self.alice.click("i:skip")
        self.assertIn("Hammasi tayyor", self.last_text())

        await self.alice.send("/cancel")
        self.assertIn("bekor qilindi", self.last_text().lower())
        self.env.assert_updates_handled()

    async def test_cancel_removes_temporary_job_dir(self) -> None:
        await self.onboard()
        parent = settings.tmp_dir / str(self.user_spec.id)
        before = set(parent.iterdir()) if parent.exists() else set()

        await self.alice.send("/new")
        await self.alice.click("g:5")
        await self.alice.click("s:0")
        await self.alice.send("Kasrlar")
        await self.alice.click("n:8")
        await self.alice.click("l:uz")
        await self.alice.click("i:skip")

        after = set(parent.iterdir()) if parent.exists() else set()
        created = after - before
        self.assertTrue(created, "job papkasi yaratilishi kerak edi")

        await self.alice.send("/cancel")
        for path in created:
            self.assertFalse(path.exists(), f"tozalanmagan: {path}")

        self.env.assert_updates_handled()

    async def test_unonboarded_user_cannot_start_lesson(self) -> None:
        await self.alice.send("Fotosintez jarayoni")
        self.assertIn("Assalomu alaykum", self.last_text())

        row = await db.get_user(self.user_spec.id)
        assert row is not None
        self.assertEqual(row["onboarded"], 0)

        await self.alice.send("/new")
        self.assertIn("Assalomu alaykum", self.last_text())

        self.env.assert_updates_handled()


if __name__ == "__main__":
    unittest.main()
