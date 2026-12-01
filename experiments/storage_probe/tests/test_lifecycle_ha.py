"""Exercise setup and removal against an isolated, synthetic HA config directory."""

import asyncio
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock, Mock
from uuid import uuid4
from zoneinfo import ZoneInfo

from homeassistant.exceptions import ConfigEntryNotReady
from custom_components.abfall_storage_probe import async_remove_entry, async_setup_entry, storage_path
from custom_components.abfall_storage_probe.core.storage import CalendarStore, preview

DATA = b'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:1\nDTSTAMP:20261201T000000Z\nDTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nEND:VEVENT\nEND:VCALENDAR\n'


class Hass:
    def __init__(self, base):
        self.config = SimpleNamespace(time_zone="Europe/Berlin", path=lambda *parts: str(Path(base).joinpath(*parts)))
        self.config_entries = SimpleNamespace(async_forward_entry_setups=AsyncMock(), async_reload=AsyncMock())

    async def async_add_executor_job(self, func, *args):
        return await asyncio.to_thread(func, *args)


class LifecycleTests(IsolatedAsyncioTestCase):
    async def test_setup_after_restore_and_remove_independently(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = Hass(tmp)
            ids = [str(uuid4()), str(uuid4())]
            for ident in ids:
                CalendarStore(storage_path(hass, ident), ZoneInfo('Europe/Berlin')).save(preview(DATA, ZoneInfo('Europe/Berlin')))
            entry = SimpleNamespace(data={'storage_id': ids[0]}, async_on_unload=Mock(), add_update_listener=Mock())
            self.assertTrue(await async_setup_entry(hass, entry))
            self.assertEqual(len(entry.runtime_data), 1)
            await async_remove_entry(hass, entry)
            self.assertFalse(storage_path(hass, ids[0]).exists())
            self.assertTrue(storage_path(hass, ids[1]).exists())

    async def test_missing_store_does_not_start_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = Hass(tmp)
            entry = SimpleNamespace(data={'storage_id': str(uuid4())}, async_on_unload=Mock(), add_update_listener=Mock())
            with self.assertRaises(ConfigEntryNotReady):
                await async_setup_entry(hass, entry)
            hass.config_entries.async_forward_entry_setups.assert_not_awaited()

    async def test_corrupt_file_does_not_start_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = Hass(tmp)
            ident = str(uuid4())
            folder = storage_path(hass, ident)
            folder.mkdir(parents=True)
            (folder / f'{uuid4()}.ics').write_text('invalid')
            entry = SimpleNamespace(data={'storage_id': ident}, async_on_unload=Mock(), add_update_listener=Mock())
            with self.assertRaises(ConfigEntryNotReady):
                await async_setup_entry(hass, entry)
            hass.config_entries.async_forward_entry_setups.assert_not_awaited()


if __name__ == '__main__':
    main()
