"""Exercise upload/confirmation using HA flow classes and isolated fake uploads."""

import asyncio
from contextlib import contextmanager
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import Mock, PropertyMock, patch
from zoneinfo import ZoneInfo

from custom_components.abfall_storage_probe.config_flow import StorageFlow, StorageOptionsFlow
from custom_components.abfall_storage_probe.core.storage import CalendarStore

MODULE = "custom_components.abfall_storage_probe.config_flow"


def event(uid, day, extra=""):
    return (f"BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:{uid}\nDTSTAMP:20261201T000000Z\nDTSTART;VALUE=DATE:{day}\nSUMMARY:Bio\n{extra}END:VEVENT\nEND:VCALENDAR\n").encode()


class Hass:
    def __init__(self, base):
        self.data = {}
        self.config = SimpleNamespace(time_zone="Europe/Berlin", path=lambda *parts: str(Path(base).joinpath(*parts)))

    async def async_add_executor_job(self, func, *args):
        return await asyncio.to_thread(func, *args)


class FlowTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addAsyncCleanup(asyncio.to_thread, self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.upload = self.base / "upload.ics"
        self.flow = StorageFlow()
        self.flow.hass = Hass(self.base)
        self.flow.async_show_form = Mock(side_effect=lambda **kw: kw)
        self.flow.async_create_entry = Mock(side_effect=lambda **kw: kw)

    @contextmanager
    def fake_upload(self, hass, file_id):
        if file_id != "upload":
            raise ValueError("missing upload")
        yield self.upload

    async def submit(self, content):
        self.upload.write_bytes(content)
        with patch(f"{MODULE}.process_uploaded_file", self.fake_upload):
            return await self.flow.async_step_user({"file": "upload"})

    def store(self):
        return CalendarStore(self.base / ".storage" / "abfall_storage_probe" / self.flow.storage_id, ZoneInfo("Europe/Berlin"))

    async def test_confirmation_and_abandon(self):
        result = await self.submit(event("one", "20270101"))
        self.assertEqual(result["step_id"], "preview")
        self.assertEqual(result["description_placeholders"]["count"], "1")
        self.assertFalse(self.store().directory.exists())
        result = await self.flow.async_step_preview({})
        self.assertEqual(result["data"]["storage_id"], self.flow.storage_id)
        self.assertEqual(len(self.store().all_pickups()), 1)

    async def test_invalid_and_recurrence_are_rejected_without_writing(self):
        for content in (b"", b"not calendar", event("one", "20270101", "RRULE:FREQ=WEEKLY\n"), b"x" * (2 * 1024 * 1024 + 1)):
            with self.subTest(length=len(content)):
                result = await self.submit(content)
                self.assertEqual(result["errors"], {"base": "invalid_file"})
        self.assertFalse(self.store().directory.exists())

    async def test_missing_upload(self):
        with patch(f"{MODULE}.process_uploaded_file", self.fake_upload):
            result = await self.flow.async_step_user({"file": "missing"})
        self.assertEqual(result["errors"], {"base": "invalid_file"})
        self.assertFalse(self.store().directory.exists())

    async def test_options_adds_file_and_changes_revision(self):
        await self.submit(event("one", "20270101"))
        await self.flow.async_step_preview({})
        options = StorageOptionsFlow()
        options.hass = self.flow.hass
        options.async_show_form = Mock(side_effect=lambda **kw: kw)
        options.async_create_entry = Mock(side_effect=lambda **kw: kw)
        self.upload.write_bytes(event("two", "20270102"))
        entry = SimpleNamespace(data={"storage_id": self.flow.storage_id})
        with patch.object(StorageOptionsFlow, "config_entry", new_callable=PropertyMock, return_value=entry), patch(f"{MODULE}.process_uploaded_file", self.fake_upload):
            result = await options.async_step_init({"file": "upload"})
            self.assertEqual(result["step_id"], "preview")
            result = await options.async_step_preview({})
        self.assertIn("revision", result["data"])
        self.assertEqual(len(self.store().all_pickups()), 2)

    async def test_parallel_conflicting_saves_are_serialized(self):
        import asyncio
        second = StorageFlow()
        second.hass = self.flow.hass
        second.storage_id = self.flow.storage_id
        second.async_show_form = Mock(side_effect=lambda **kw: kw)
        second.async_create_entry = Mock(side_effect=lambda **kw: kw)
        await self.submit(event("one", "20270101"))
        with patch(f"{MODULE}.process_uploaded_file", self.fake_upload):
            self.upload.write_bytes(event("one", "20270102"))
            await second.async_step_user({"file": "upload"})
        outcomes = await asyncio.gather(self.flow.async_step_preview({}), second.async_step_preview({}))
        self.assertEqual(sum(result.get("errors", {}).get("base") == "save_failed" for result in outcomes), 1)
        self.assertEqual(len(self.store().files()), 1)
        self.assertEqual(len(self.store().all_pickups()), 1)

    async def test_conflict_keeps_previous_data(self):
        await self.submit(event("one", "20270101"))
        await self.flow.async_step_preview({})
        await self.submit(event("one", "20270102"))
        result = await self.flow.async_step_preview({})
        self.assertEqual(result["errors"], {"base": "save_failed"})
        self.assertEqual(self.store().all_pickups()[0].day.isoformat(), "2027-01-01")
        self.assertEqual(len(self.store().files()), 1)


if __name__ == "__main__":
    main()
