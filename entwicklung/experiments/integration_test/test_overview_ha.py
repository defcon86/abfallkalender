"""Exercise calendar-wide HA entities with synthetic schedule snapshots."""

from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import Mock, patch

from custom_components import abfallkalender
from custom_components.abfallkalender.binary_sensor import PickupDaySensor
from custom_components.abfallkalender.core.calendar_window import Occurrence
from custom_components.abfallkalender.core.schedule import Schedule
from custom_components.abfallkalender.sensor import NextCalendarPickup, NextPickupDisplay


def translated_texts(language):
    root = Path(abfallkalender.__file__).parent
    data = json.loads((root / 'translations' / f'{language}.json').read_text())
    return {f'component.abfallkalender.common.{key}': value for key, value in data['common'].items()}


class OverviewTests(TestCase):
    def setUp(self):
        self.today = date(2027, 1, 1)
        self.tomorrow = date(2027, 1, 2)
        self.coordinator = SimpleNamespace(
            last_update_success=True, data=None, texts=translated_texts('de'),
            is_bin_ready=Mock(side_effect=lambda day, name: day == self.tomorrow and name == 'Bio'),
        )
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
        self.assertEqual(self.next.extra_state_attributes['abholungen'], [
            {'name': 'Bio', 'bild': None, 'bereit': True},
            {'name': 'Papier', 'bild': None, 'bereit': False},
        ])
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

    def test_preview_keeps_known_dates_separate_from_conflicts_and_missing_days(self):
        conflict = Occurrence('id', None, 'Papier', self.today)
        self.coordinator.data = Schedule(
            self.today, date(2027, 2, 1), {}, (conflict,), (),
            {self.today: ('Rest',), self.tomorrow: ('Bio', 'Papier'), date(2027, 1, 6): ('Bio',)},
        )
        self.assertIsNone(self.next.native_value)
        attrs = self.next.extra_state_attributes
        self.assertNotIn('abholungen', attrs)
        self.assertEqual(attrs['vorschau_unbekannt'], ['2027-01-01', '2027-01-07'])
        self.assertEqual([group['datum'] for group in attrs['vorschau']], ['2027-01-02', '2027-01-06'])
        first, second = attrs['vorschau']
        self.assertEqual([item['name'] for item in first['abholungen']], ['Bio', 'Papier'])
        self.assertTrue(first['abholungen'][0]['bereit'])
        self.assertFalse(second['abholungen'][0]['bereit'])

    def test_localizes_display_and_hints_with_stable_sensor_data(self):
        display = NextPickupDisplay(self.coordinator, self.entry)
        for language, tomorrow, later in (
            ('de', 'Morgen', '03.01.2027'),
            ('en', 'Tomorrow', '01/03/2027'),
        ):
            with self.subTest(language=language):
                self.coordinator.texts = translated_texts(language)
                self.coordinator.data = Schedule(self.today, date(2027, 2, 1), {}, (), (), {self.tomorrow: ('Bio',)})
                self.assertEqual(display.native_value, tomorrow)
                self.assertEqual(display.extra_state_attributes['abholdatum'], '2027-01-02')
                self.assertEqual(display.extra_state_attributes['abfallarten'], ['Bio'])
                self.assertTrue(self.tomorrow_sensor.is_on)
                later_date = date(2027, 1, 3)
                self.coordinator.data = Schedule(self.today, date(2027, 2, 1), {}, (), (), {later_date: ('Bio',)})
                self.assertEqual(display.native_value, later)
                self.coordinator.data = Schedule(self.today, date(2027, 2, 1), {}, (), (), {})
                self.assertEqual(
                    self.next.extra_state_attributes['hinweis'],
                    self.coordinator.texts['component.abfallkalender.common.unknown_schedule'],
                )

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
