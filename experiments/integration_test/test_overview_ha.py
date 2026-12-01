"""Exercise calendar-wide HA entities with synthetic schedule snapshots."""

from datetime import date
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch

from custom_components.abfallkalender.binary_sensor import PickupDaySensor
from custom_components.abfallkalender.core.calendar_window import Occurrence
from custom_components.abfallkalender.core.schedule import Schedule
from custom_components.abfallkalender.sensor import NextCalendarPickup


class OverviewTests(TestCase):
    def setUp(self):
        self.today = date(2027, 1, 1)
        self.tomorrow = date(2027, 1, 2)
        self.coordinator = SimpleNamespace(last_update_success=True, data=None)
        self.entry = SimpleNamespace(entry_id='test', title='Abfallkalender', options={})
        self.next = NextCalendarPickup(self.coordinator, self.entry)
        self.today_sensor = PickupDaySensor(self.coordinator, self.entry, 0)
        self.tomorrow_sensor = PickupDaySensor(self.coordinator, self.entry, 1)
        self.clock = patch('homeassistant.util.dt.now')
        self.now = self.clock.start()
        self.now.return_value.date.return_value = self.today
        self.addCleanup(self.clock.stop)

    def test_multiple_pickups_and_shared_device(self):
        self.coordinator.data = Schedule(self.today, date(2027,2,1), {}, (), (), {self.tomorrow: ('Bio', 'Papier')})
        self.assertEqual(self.next.native_value, self.tomorrow)
        self.assertEqual(self.next.extra_state_attributes['abfallarten'], ['Bio', 'Papier'])
        self.assertFalse(self.today_sensor.is_on)
        self.assertTrue(self.tomorrow_sensor.is_on)
        self.assertEqual(self.tomorrow_sensor.extra_state_attributes['abfallarten'], ['Bio', 'Papier'])
        self.assertEqual(self.next.device_info, self.today_sensor.device_info)
        self.assertEqual(self.next.device_info, self.tomorrow_sensor.device_info)

    def test_empty_or_ambiguous_is_unknown(self):
        self.coordinator.data = Schedule(self.today, date(2027,2,1), {}, (), (), {})
        self.assertIsNone(self.next.native_value)
        self.assertIsNone(self.today_sensor.is_on)
        self.assertIsNone(self.tomorrow_sensor.is_on)
        ambiguous = Occurrence('id', None, 'Bio', self.tomorrow)
        self.coordinator.data = Schedule(self.today, date(2027,2,1), {}, (ambiguous,), (), {})
        self.assertIsNone(self.next.native_value)
        self.assertIsNone(self.tomorrow_sensor.is_on)
        self.assertIn('hinweis', self.tomorrow_sensor.extra_state_attributes)

    def test_failure_and_stale_day_are_unavailable(self):
        self.coordinator.data = Schedule(self.today, date(2027,2,1), {}, (), (), {self.tomorrow: ('Bio',)})
        self.coordinator.last_update_success = False
        self.assertFalse(self.next.available)
        self.assertFalse(self.today_sensor.available)
        self.assertIsNone(self.next.native_value)
        self.coordinator.last_update_success = True
        self.now.return_value.date.return_value = self.tomorrow
        self.assertFalse(self.next.available)
        self.assertFalse(self.tomorrow_sensor.available)
        self.assertIsNone(self.tomorrow_sensor.is_on)


if __name__ == '__main__':
    main()
