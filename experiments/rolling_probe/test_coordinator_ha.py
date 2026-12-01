"""Run against HA libraries; only synthetic calendars are created."""

import tempfile
from datetime import date
from pathlib import Path
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import Mock, patch
from uuid import uuid4
from zoneinfo import ZoneInfo

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity, UpdateFailed
from waste_collection_core.matching import Rule
from waste_collection_core.storage import CalendarStore
from rolling_probe.coordinator import RollingCoordinator
from rolling_probe.sensors import RollingPickupSensor

DATA = b'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:1\nDTSTAMP:20261201T000000Z\nDTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nRRULE:FREQ=WEEKLY\nEND:VEVENT\nEND:VCALENDAR\n'


class CoordinatorTests(IsolatedAsyncioTestCase):
    async def test_sensor_availability_tracks_failed_refresh_and_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            folder = Path(tmp) / 'data'; folder.mkdir()
            filename = folder / f'{uuid4()}.ics'; filename.write_bytes(DATA)
            coordinator = RollingCoordinator(hass, CalendarStore(folder, ZoneInfo('Europe/Berlin')), [Rule('bio','exact','Bio')], days=14)
            day_sensor = RollingPickupSensor(coordinator, 'entry', 'bio', 'Bio', True)
            date_sensor = RollingPickupSensor(coordinator, 'entry', 'bio', 'Bio', False)
            with patch('rolling_probe.coordinator.dt_util.now') as now:
                now.return_value.date.return_value = date(2027,1,1)
                self.assertFalse(day_sensor.available)
                await coordinator.async_refresh()
                self.assertTrue(day_sensor.available)
                self.assertEqual(day_sensor.native_value, 0)
                self.assertEqual(date_sensor.native_value, date(2027,1,1))
                now.return_value.date.return_value = date(2027,1,2)
                self.assertFalse(day_sensor.available)
                await coordinator.async_refresh()
                self.assertTrue(day_sensor.available)
                self.assertEqual(day_sensor.native_value, 6)
                filename.write_bytes(b'broken')
                await coordinator.async_refresh()
                self.assertFalse(day_sensor.available)
                self.assertIsNone(day_sensor.native_value)
            await hass.async_stop(force=True)

    async def test_missing_and_conflicting_assignments_are_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            folder = Path(tmp) / 'data'; folder.mkdir()
            (folder / f'{uuid4()}.ics').write_bytes(DATA)
            rules = [Rule('a','exact','Bio'), Rule('b','exact','BIO'), Rule('c','exact','Papier')]
            coordinator = RollingCoordinator(hass, CalendarStore(folder, ZoneInfo('Europe/Berlin')), rules, days=14)
            with patch('rolling_probe.coordinator.dt_util.now') as now:
                now.return_value.date.return_value = date(2027,1,1)
                await coordinator.async_refresh()
                for waste_id in ('a', 'b', 'c'):
                    sensor = RollingPickupSensor(coordinator, 'entry', waste_id, 'Test', True)
                    self.assertTrue(sensor.available)
                    self.assertIsNone(sensor.native_value)
                self.assertEqual(len(coordinator.data.conflicts), 2)
            await hass.async_stop(force=True)

    async def test_daily_schedule_returns_unsubscribe(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            coordinator = RollingCoordinator(hass, CalendarStore(Path(tmp), ZoneInfo('Europe/Berlin')), [])
            unsubscribe = Mock()
            with patch('rolling_probe.coordinator.async_track_time_change', return_value=unsubscribe) as schedule:
                self.assertIs(coordinator.async_schedule_midnight(), unsubscribe)
            self.assertEqual(schedule.call_args.kwargs, {'hour': 0, 'minute': 0, 'second': 0})
            self.assertIs(schedule.call_args.args[0], hass)
            await hass.async_stop(force=True)

    async def test_coordinator_marks_failed_refresh_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            folder = Path(tmp) / 'data'; folder.mkdir()
            filename = folder / f'{uuid4()}.ics'; filename.write_bytes(DATA)
            coordinator = RollingCoordinator(hass, CalendarStore(folder, ZoneInfo('Europe/Berlin')), [Rule('bio','exact','Bio')], days=14)
            entity = CoordinatorEntity(coordinator)
            with patch('rolling_probe.coordinator.dt_util.now') as now:
                now.return_value.date.return_value = date(2027,1,1)
                await coordinator.async_refresh()
                self.assertTrue(coordinator.last_update_success)
                self.assertTrue(entity.available)
                self.assertEqual(coordinator.data.next_by_waste['bio'].day, date(2027,1,1))
                filename.write_bytes(b'broken')
                await coordinator.async_refresh()
                self.assertFalse(coordinator.last_update_success)
                self.assertFalse(entity.available)
                self.assertIsNotNone(coordinator.last_exception)
            await hass.async_stop(force=True)

    async def test_refresh_advances_window_and_handles_invalid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            folder = Path(tmp) / 'data'; folder.mkdir()
            filename = folder / f'{uuid4()}.ics'; filename.write_bytes(DATA)
            store = CalendarStore(folder, ZoneInfo('Europe/Berlin'))
            coordinator = RollingCoordinator(hass, store, [Rule('bio','exact','Bio')], days=14)
            with patch('rolling_probe.coordinator.dt_util.now') as now:
                now.return_value.date.return_value = date(2027,1,1)
                first = await coordinator._async_update_data()
                self.assertEqual(first.next_by_waste['bio'].day, date(2027,1,1))
                now.return_value.date.return_value = date(2027,1,2)
                second = await coordinator._async_update_data()
                self.assertEqual(second.next_by_waste['bio'].day, date(2027,1,8))
                filename.write_bytes(b'broken')
                with self.assertRaises(UpdateFailed):
                    await coordinator._async_update_data()
            await hass.async_stop(force=True)


if __name__ == '__main__':
    main()
