"""Exercise file management against synthetic calendars in temporary HA configs."""

from contextlib import contextmanager
from datetime import date
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import Mock, PropertyMock, patch

import probatio
from homeassistant.core import HomeAssistant
from homeassistant.helpers.config_validation import custom_serializer
from custom_components.abfallkalender import SeriesCoordinator, storage_path
from custom_components.abfallkalender.config_flow import SeriesOptionsFlow, file_choices, remove_file, save_candidate
from custom_components.abfallkalender.core.calendar import CalendarError
from custom_components.abfallkalender.core.storage import CalendarStore
from homeassistant.util import dt as dt_util

TODAY = date(2026, 12, 1)


def calendar(uid, title, day):
    return (f'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:{uid}\r\n'
            f'DTSTART;VALUE=DATE:{day}\r\nSUMMARY:{title}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n').encode()


class FileManagementTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = TemporaryDirectory()
        self.hass = HomeAssistant(self.temp.name)
        from uuid import uuid4
        self.storage_id = str(uuid4())
        self.original = calendar('bio', 'Biotonne', '20261202')
        self.other = calendar('paper', 'Papier', '20270104')
        self.replacement = calendar('bio', 'Biotonne', '20261209')
        save_candidate(self.hass, self.storage_id, self.original, TODAY)
        save_candidate(self.hass, self.storage_id, self.other, TODAY)
        self.folder = storage_path(self.hass, self.storage_id)
        self.ident = next(p.stem for p in self.folder.glob('*.ics') if p.read_bytes() == self.original)
        self.other_id = next(p.stem for p in self.folder.glob('*.ics') if p.read_bytes() == self.other)
        self.entry = SimpleNamespace(data={'storage_id': self.storage_id}, options={'graphics': {'id': 'red'}, 'revision': 'old'})

    async def asyncTearDown(self):
        await self.hass.async_stop(force=True)
        self.temp.cleanup()

    def choice(self, identifier):
        return next(x for x in file_choices(self.hass, self.storage_id, TODAY) if x[0] == identifier)

    def flow(self):
        flow = SeriesOptionsFlow(); flow.hass = self.hass; flow.storage_id = self.storage_id
        flow.async_show_form = Mock(side_effect=lambda **kw: kw)
        flow.async_create_entry = Mock(side_effect=lambda **kw: kw)
        flow.async_abort = Mock(side_effect=lambda **kw: kw)
        return flow

    async def test_replace_validates_before_commit_and_preserves_id_and_other_file(self):
        _, digest, label = self.choice(self.ident)
        self.assertIn('2026-12-02 – 2026-12-02 · 1', label)
        save_candidate(self.hass, self.storage_id, self.replacement, TODAY, self.ident, digest)
        self.assertEqual((self.folder / f'{self.ident}.ics').read_bytes(), self.replacement)
        self.assertEqual((self.folder / f'{self.other_id}.ics').read_bytes(), self.other)
        self.assertEqual(len(list(self.folder.glob('*.ics'))), 2)

    async def test_invalid_conflicting_and_stale_replacements_leave_original(self):
        _, digest, _ = self.choice(self.ident)
        for candidate in (b'invalid', calendar('paper', 'Konflikt', '20270104')):
            with self.assertRaises((CalendarError, ValueError)):
                save_candidate(self.hass, self.storage_id, candidate, TODAY, self.ident, digest)
            self.assertEqual((self.folder / f'{self.ident}.ics').read_bytes(), self.original)
        with self.assertRaises(ValueError):
            save_candidate(self.hass, self.storage_id, self.replacement, TODAY, self.ident, 'stale')
        self.assertEqual((self.folder / f'{self.ident}.ics').read_bytes(), self.original)
        self.assertFalse(list(self.folder.glob('.stage-*')))

    async def test_remove_confirmation_stale_and_last_file(self):
        _, digest, _ = self.choice(self.ident)
        with self.assertRaises(ValueError):
            remove_file(self.hass, self.storage_id, self.ident, 'stale', TODAY)
        self.assertTrue((self.folder / f'{self.ident}.ics').exists())
        remove_file(self.hass, self.storage_id, self.ident, digest, TODAY)
        self.assertFalse((self.folder / f'{self.ident}.ics').exists())
        _, other_digest, _ = self.choice(self.other_id)
        with self.assertRaises(ValueError):
            remove_file(self.hass, self.storage_id, self.other_id, other_digest, TODAY)
        self.assertEqual((self.folder / f'{self.other_id}.ics').read_bytes(), self.other)

    async def test_replacement_does_not_resurrect_a_removed_file(self):
        _, digest, _ = self.choice(self.ident)
        remove_file(self.hass, self.storage_id, self.ident, digest, TODAY)
        with self.assertRaises(ValueError):
            save_candidate(self.hass, self.storage_id, self.replacement, TODAY, self.ident, digest)
        self.assertFalse((self.folder / f'{self.ident}.ics').exists())

    async def test_options_preview_cancel_and_confirm_preserve_graphics(self):
        flow = self.flow()
        candidate = Path(self.temp.name) / 'upload.ics'; candidate.write_bytes(self.replacement)
        @contextmanager
        def upload(_hass, _id):
            yield candidate
        with patch.object(SeriesOptionsFlow, 'config_entry', new_callable=PropertyMock, return_value=self.entry), patch('custom_components.abfallkalender.config_flow.process_uploaded_file', upload), patch('homeassistant.util.dt.now') as now:
            now.return_value.date.return_value = TODAY
            self.assertEqual((await flow.async_step_replace_file())['step_id'], 'replace_file')
            self.assertEqual((await flow.async_step_replace_file({'calendar_file': self.ident}))['step_id'], 'replacement')
            self.assertEqual((await flow.async_step_replacement({'file': 'file'}))['step_id'], 'replace_preview')
            self.assertEqual((self.folder / f'{self.ident}.ics').read_bytes(), self.original)
            result = await flow.async_step_replace_preview({})
            self.assertEqual(result['data']['graphics'], {'id': 'red'})
            self.assertEqual((self.folder / f'{self.ident}.ics').read_bytes(), self.replacement)

    async def test_remove_options_does_not_remove_before_confirmation(self):
        flow = self.flow()
        with patch.object(SeriesOptionsFlow, 'config_entry', new_callable=PropertyMock, return_value=self.entry), patch('homeassistant.util.dt.now') as now:
            now.return_value.date.return_value = TODAY
            await flow.async_step_remove_file()
            self.assertEqual((await flow.async_step_remove_file({'calendar_file': self.ident}))['step_id'], 'remove_confirm')
            self.assertTrue((self.folder / f'{self.ident}.ics').exists())
            result = await flow.async_step_remove_confirm({})
            self.assertEqual(result['data']['graphics'], {'id': 'red'})
            self.assertFalse((self.folder / f'{self.ident}.ics').exists())

    async def test_coordinator_sees_replacement_and_removal_after_refresh(self):
        entry = SimpleNamespace(data={'storage_id': self.storage_id}, entry_id='test', async_on_unload=Mock())
        store = CalendarStore(self.folder, dt_util.get_time_zone(self.hass.config.time_zone))
        coordinator = SeriesCoordinator(self.hass, entry, store)
        with patch('homeassistant.util.dt.now') as now:
            now.return_value.date.return_value = TODAY
            await coordinator.async_refresh()
            self.assertEqual(min(coordinator.data.day_wastes), date(2026, 12, 2))
            _, digest, _ = self.choice(self.ident)
            save_candidate(self.hass, self.storage_id, self.replacement, TODAY, self.ident, digest)
            await coordinator.async_refresh()
            self.assertEqual(min(coordinator.data.day_wastes), date(2026, 12, 9))
            restarted = SeriesCoordinator(self.hass, entry, CalendarStore(self.folder, store.local_tz))
            await restarted.async_refresh()
            self.assertEqual(min(restarted.data.day_wastes), date(2026, 12, 9))
            _, digest, _ = self.choice(self.ident)
            remove_file(self.hass, self.storage_id, self.ident, digest, TODAY)
            await coordinator.async_refresh()
            self.assertEqual(min(coordinator.data.day_wastes), date(2027, 1, 4))
            self.assertEqual(len(coordinator.data.next_by_waste), 1)

    async def test_real_home_assistant_menu_and_selector_schema(self):
        flow = SeriesOptionsFlow()
        flow.hass = self.hass
        flow.handler = 'test-entry'
        flow.flow_id = 'test-flow'
        flow.context = {}
        with patch.object(SeriesOptionsFlow, 'config_entry', new_callable=PropertyMock, return_value=self.entry), patch('homeassistant.util.dt.now') as now:
            now.return_value.date.return_value = TODAY
            menu = await flow.async_step_init()
            self.assertIn('replace_file', menu['menu_options'])
            self.assertIn('remove_file', menu['menu_options'])
            self.assertIn('graphics', menu['menu_options'])
            result = await flow.async_step_replace_file()
            self.assertEqual(result['step_id'], 'replace_file')
            self.assertEqual(result['data_schema']({'calendar_file': self.ident})['calendar_file'], self.ident)
            selected = await flow.async_step_replace_file({'calendar_file': self.ident})
            self.assertEqual(selected['step_id'], 'replacement')

    async def test_graphics_form_displays_and_updates_all_assignments_together(self):
        names = {'biotonne': 'Biotonne', 'papier': 'Papier', 'restmüll': 'Restmüll'}
        bio, paper, residual = (hashlib.sha256(key.encode()).hexdigest() for key in names)
        self.entry.runtime_data = SimpleNamespace(names=names)
        self.entry.options['graphics'] = {bio: 'brown', paper: 'blue', 'past-title': 'orange'}
        flow = self.flow()

        with patch.object(SeriesOptionsFlow, 'config_entry', new_callable=PropertyMock, return_value=self.entry):
            result = await flow.async_step_graphics()
            fields = probatio.to_field_list(result['data_schema'], custom_serializer=custom_serializer)
            self.assertEqual([(field['name'], field['default']) for field in fields], [
                ('„Biotonne“', 'brown'), ('„Papier“', 'blue'), ('„Restmüll“', 'none'),
            ])
            self.assertTrue(all(field['selector']['select']['translation_key'] == 'bin_graphic' for field in fields))
            self.assertEqual(result['step_id'], 'graphics')
            flow.async_create_entry.assert_not_called()
            # Keep an assignment changed elsewhere while the form was open.
            self.entry.options['graphics'][bio] = 'green'
            submitted = result['data_schema']({
                '„Biotonne“': 'brown', '„Papier“': 'none', '„Restmüll“': 'black',
            })
            updated = await flow.async_step_graphics(submitted)

        self.assertEqual(updated['data'], {
            'graphics': {bio: 'green', residual: 'black', 'past-title': 'orange'},
            'revision': 'old',
        })
        self.assertEqual(self.entry.options['graphics'][paper], 'blue')


if __name__ == '__main__':
    main()
