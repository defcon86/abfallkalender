"""Run inside the HA test container; uses only synthetic dates and titles."""

from datetime import date, datetime
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase, main
from unittest.mock import AsyncMock, Mock, patch
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import SensorEntity
from custom_components.abfall_storage_probe.sensor import PickupSensor, title_key

MODULE = "custom_components.abfall_storage_probe.sensor"
ENTRY = SimpleNamespace(entry_id="test", title="Test")
ZONE = ZoneInfo("Europe/Berlin")


def make_sensor(days, *dates):
    return PickupSensor(ENTRY, "bio", "Bio", [SimpleNamespace(day=day) for day in dates], days)


class SensorTests(TestCase):
    def test_date_boundaries_and_empty(self):
        target = date(2027, 1, 1)
        sensor_date = make_sensor(False, target, date(2027, 1, 5))
        sensor_days = make_sensor(True, target, date(2027, 1, 5))
        cases = [(date(2026, 12, 31), target, 1), (target, target, 0), (date(2027, 1, 2), date(2027, 1, 5), 3), (date(2027, 1, 6), None, None)]
        for today, expected_date, expected_days in cases:
            with self.subTest(today=today), patch(f"{MODULE}.dt_util.now") as clock:
                clock.return_value.date.return_value = today
                self.assertEqual(sensor_date.native_value, expected_date)
                self.assertEqual(sensor_days.native_value, expected_days)

    def test_dst_transition_is_calendar_day_difference(self):
        sensor = make_sensor(True, date(2027, 3, 29))
        with patch(f"{MODULE}.dt_util.now", return_value=datetime(2027, 3, 28, 23, 30, tzinfo=ZONE)):
            self.assertEqual(sensor.native_value, 1)

    def test_midnight_requests_state_refresh(self):
        sensor = make_sensor(True, date(2027, 1, 1))
        with patch.object(sensor, "async_write_ha_state") as write:
            sensor._midnight(datetime(2027, 1, 1, tzinfo=ZONE))
            write.assert_called_once_with()

    def test_title_normalization(self):
        self.assertEqual(title_key("  BIOtÖnne "), title_key("bioto\u0308nne"))


class SchedulingTests(IsolatedAsyncioTestCase):
    async def test_subscription_and_cleanup_registration(self):
        sensor = make_sensor(True, date(2027, 1, 1))
        sensor.hass = Mock()
        remove = Mock()
        with patch.object(SensorEntity, "async_added_to_hass", new_callable=AsyncMock), patch(f"{MODULE}.async_track_time_change", return_value=remove) as schedule, patch.object(sensor, "async_on_remove") as on_remove:
            await sensor.async_added_to_hass()
        schedule.assert_called_once_with(sensor.hass, sensor._midnight, hour=0, minute=0, second=0)
        on_remove.assert_called_once_with(remove)


if __name__ == "__main__":
    main()
