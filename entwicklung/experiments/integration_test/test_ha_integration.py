"""Exercise the isolated flow and sensors with synthetic files dates in HA."""

import asyncio
from contextlib import contextmanager
from datetime import date
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import Mock, PropertyMock, patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, UrlManager
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.dashboard import LovelaceStorage
from homeassistant.components.lovelace.resources import ResourceStorageCollection, ResourceYAMLCollection
from homeassistant.core import HomeAssistant
from custom_components.abfallkalender import (
    DashboardCardView, SeriesCoordinator, _async_sync_card_resource, storage_path,
)
from custom_components.abfallkalender.config_flow import SeriesFlow, SeriesOptionsFlow, save_candidate
from custom_components.abfallkalender.core.calendar import CalendarError
from custom_components.abfallkalender.core.storage import CalendarStore
from custom_components.abfallkalender.sensor import NextCalendarPickup, async_setup_entry
from homeassistant.util import dt as dt_util

FIXTURE = Path('/tmp/abfall_integration_test/serie.ics')


class DashboardCardTest(IsolatedAsyncioTestCase):
    async def test_resource_is_shared_and_only_automatic_registration_is_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            resources = ResourceStorageCollection(hass, LovelaceStorage(hass, None))
            hass.data[LOVELACE_DATA] = SimpleNamespace(resources=resources)
            hass.config_entries = SimpleNamespace(async_entries=Mock(return_value=[object(), object()]))
            await asyncio.gather(_async_sync_card_resource(hass), _async_sync_card_resource(hass))
            [automatic] = resources.async_items()
            self.assertEqual(automatic['type'], 'module')
            self.assertTrue(automatic['url'].startswith(DashboardCardView.url + '?'))

            hass.config_entries.async_entries.return_value = [object()]
            await _async_sync_card_resource(hass)
            self.assertEqual(resources.async_items(), [automatic])

            hass.config_entries.async_entries.return_value = []
            await _async_sync_card_resource(hass)
            self.assertEqual(resources.async_items(), [])

            manual = await resources.async_create_item({
                'res_type': 'module', 'url': f'https://ha.example{DashboardCardView.url}?v=old',
            })
            hass.config_entries.async_entries.return_value = [object()]
            await _async_sync_card_resource(hass)
            hass.config_entries.async_entries.return_value = []
            await _async_sync_card_resource(hass)
            self.assertEqual(resources.async_items(), [manual])
            await hass.async_stop(force=True)

    async def test_yaml_resources_and_extra_modules_are_respected(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            hass.config_entries = SimpleNamespace(async_entries=Mock(return_value=[object()]))
            hass.data[LOVELACE_DATA] = SimpleNamespace(resources=ResourceYAMLCollection([]))
            await _async_sync_card_resource(hass)
            self.assertEqual(hass.data[LOVELACE_DATA].resources.async_items(), [])

            resources = ResourceStorageCollection(hass, LovelaceStorage(hass, None))
            hass.data[LOVELACE_DATA].resources = resources
            hass.data[DATA_EXTRA_MODULE_URL] = UrlManager(Mock(), [DashboardCardView.url])
            await _async_sync_card_resource(hass)
            self.assertEqual(resources.async_items(), [])
            await hass.async_stop(force=True)

    async def test_registered_urls_follow_module_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            module_path = Path(tmp) / 'abfallkalender-card.js'
            module_path.write_bytes(b'export const revision = 1;')
            view = DashboardCardView(hass)
            app = web.Application()
            app.router.add_get(view.url, view.get)

            with patch.object(view, '_module_path', module_path):
                async with TestClient(TestServer(app)) as client:
                    async with client.get(view.url, allow_redirects=False) as response:
                        self.assertEqual(response.status, 302)
                        self.assertEqual(response.headers['Cache-Control'], 'no-store')
                        first_revision = response.headers['Location']
                    async with client.get(first_revision) as response:
                        self.assertIn('immutable', response.headers['Cache-Control'])
                        self.assertEqual(await response.read(), b'export const revision = 1;')

                    module_path.write_bytes(b'export const revision = 2;')
                    async with client.get(f'{view.url}?v=manual-version') as response:
                        self.assertNotEqual(response.url.raw_path_qs, first_revision)
                        self.assertEqual(await response.read(), b'export const revision = 2;')
                        latest_revision = response.url.raw_path_qs
                    async with client.get(view.url) as response:
                        self.assertEqual(response.url.raw_path_qs, latest_revision)
            await hass.async_stop(force=True)


class SeriesTest(IsolatedAsyncioTestCase):
    async def test_conflicting_followup_does_not_replace_firstor_create_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            flow = SeriesFlow(); flow.hass = hass
            candidate = FIXTURE.read_bytes()
            today = date(2026,12,1)
            await hass.async_add_executor_job(save_candidate, hass, flow.storage_id, candidate, today)
            folder = storage_path(hass, flow.storage_id)
            existing = next(folder.glob('*.ics'))
            with self.assertRaises(CalendarError):
                await hass.async_add_executor_job(save_candidate, hass, flow.storage_id, candidate.replace(b'SUMMARY:Biotonne', b'SUMMARY:Restmuell'), today)
            self.assertEqual(existing.read_bytes(), candidate)
            self.assertEqual(len(list(folder.glob('*.ics'))), 1)
            self.assertFalse(list(folder.glob('.stage-*')))
            await hass.async_stop(force=True)

    async def test_failed_first_save_removes_empty_st_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            flow = SeriesFlow(); flow.hass = hass
            with self.assertRaises(CalendarError):
                await hass.async_add_executor_job(save_candidate, hass, flow.storage_id, b'invalid', date(2026,12,1))
            self.assertFalse(storage_path(hass, flow.storage_id).exists())
            await hass.async_stop(force=True)

    async def test_options_add_new_title_and_dynamic_sensor_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            initial = SeriesFlow(); initial.hass = hass
            candidate = FIXTURE.read_bytes()
            today = date(2026,12,1)
            await hass.async_add_executor_job(save_candidate, hass, initial.storage_id, candidate, today)
            entry = SimpleNamespace(data={'storage_id': initial.storage_id}, entry_id='test', title='Test', options={}, async_on_unload=Mock(), add_update_listener=Mock())
            store = CalendarStore(storage_path(hass, initial.storage_id), dt_util.get_time_zone(hass.config.time_zone))
            coordinator = SeriesCoordinator(hass, entry, store)
            entry.runtime_data = coordinator
            entities = []
            with patch('homeassistant.util.dt.now') as now:
                now.return_value.date.return_value = today
                await coordinator.async_refresh()
                await async_setup_entry(hass, entry, lambda items: entities.extend(items))
                self.assertEqual(len(entities), 4)
                second = Path(tmp) / 'second.ics'
                second.write_bytes(candidate.replace(b'synthetic-bio-series', b'synthetic-paper-series').replace(b'Biotonne', b'Papiertonne'))
                @contextmanager
                def upload(_hass, _id):
                    yield second
                options = SeriesOptionsFlow(); options.hass = hass
                options.async_show_form = Mock(side_effect=lambda **kw: kw)
                options.async_create_entry = Mock(side_effect=lambda **kw: kw)
                with patch.object(SeriesOptionsFlow, 'config_entry', new_callable=PropertyMock, return_value=entry), patch('custom_components.abfallkalender.config_flow.process_uploaded_file', upload):
                    options.storage_id = initial.storage_id
                    self.assertEqual((await options.async_step_user({'file': 'file'}))['description_placeholders']['count'], '2')
                    self.assertIn('revision', (await options.async_step_preview({}))['data'])
                await coordinator.async_refresh()
                self.assertEqual(len(list(storage_path(hass, initial.storage_id).glob('*.ics'))), 2)
                self.assertEqual(len(entities), 6)
                self.assertEqual(entities[4].native_value, date(2026,12,2))
                self.assertEqual(entities[5].native_value, 1)
            await hass.async_stop(force=True)

    async def test_timed_recurrence_upload_and_sensor(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            flow = SeriesFlow(); flow.hass = hass
            flow.async_show_form = Mock(side_effect=lambda **kw: kw)
            flow.async_create_entry = Mock(side_effect=lambda **kw: kw)
            today = date(2026,12,1)
            @contextmanager
            def upload(_hass, _id):
                yield Path('/tmp/abfall_integration_test/zeitserie.ics')
            with patch('custom_components.abfallkalender.config_flow.process_uploaded_file', upload), patch('homeassistant.util.dt.now') as now:
                now.return_value.date.return_value = today
                form = await flow.async_step_user({'file': 'file'})
                self.assertEqual(form['description_placeholders']['count'], '3')
                self.assertEqual((await flow.async_step_preview({}))['data']['storage_id'], flow.storage_id)
            folder = storage_path(hass, flow.storage_id)
            entry = SimpleNamespace(data={'storage_id': flow.storage_id}, entry_id='test', title='Test', options={}, async_on_unload=Mock(), add_update_listener=Mock())
            coordinator = SeriesCoordinator(hass, entry, CalendarStore(folder, dt_util.get_time_zone(hass.config.time_zone)))
            entry.runtime_data = coordinator
            entities = []
            with patch('homeassistant.util.dt.now') as now:
                now.return_value.date.return_value = today
                await coordinator.async_refresh()
                await async_setup_entry(hass, entry, lambda items: entities.extend(items))
                self.assertEqual(len(entities), 4)
                self.assertEqual(entities[0].native_value, date(2027,3,21))
                self.assertEqual(entities[1].native_value, 110)
            await hass.async_stop(force=True)

    async def test_confirmation_refresh_and_sensors(self):
        with tempfile.TemporaryDirectory() as tmp:
            hass = HomeAssistant(tmp)
            flow = SeriesFlow(); flow.hass = hass
            flow.async_show_form = Mock(side_effect=lambda **kw: kw)
            flow.async_create_entry = Mock(side_effect=lambda **kw: kw)

            @contextmanager
            def upload(_hass, _id):
                yield FIXTURE

            with patch('custom_components.abfallkalender.config_flow.process_uploaded_file', upload), patch('homeassistant.util.dt.now') as now:
                now.return_value.date.return_value = date(2026,12,1)
                result = await flow.async_step_user({'file': 'unused'})
                self.assertEqual(result['description_placeholders']['count'], '2')
                self.assertFalse(storage_path(hass, flow.storage_id).exists())
                result = await flow.async_step_preview({})
                self.assertEqual(result['data']['storage_id'], flow.storage_id)
                folder = storage_path(hass, flow.storage_id)
                self.assertEqual(len(list(folder.glob('*.ics'))),1)
                entry = SimpleNamespace(data={'storage_id': flow.storage_id}, entry_id='test', title='Test', options={}, async_on_unload=Mock(), add_update_listener=Mock())
                store = CalendarStore(folder, dt_util.get_time_zone(hass.config.time_zone))
                coordinator = SeriesCoordinator(hass, entry, store)
                entry.runtime_data = coordinator
                await coordinator.async_refresh()
                entities = []
                await async_setup_entry(hass, entry, lambda items: entities.extend(items))
                self.assertEqual(len(entities), 4)
                self.assertEqual(entities[0].device_info['name'], 'Biotonne')
                self.assertEqual(entities[0].device_info, entities[1].device_info)
                self.assertEqual(entities[0].native_value, date(2026,12,2))
                self.assertEqual(entities[1].native_value, 1)
                overview = next(entity for entity in entities if isinstance(entity, NextCalendarPickup))
                pickup_day = date(2026, 12, 2)
                later_day = date(2026, 12, 24)
                self.assertFalse(overview.extra_state_attributes['abholungen'][0]['bereit'])
                self.assertFalse(await coordinator.async_set_bin_ready(later_day, 'Biotonne', True))
                self.assertFalse(await coordinator.async_set_bin_ready(pickup_day, 'Papier', True))
                self.assertTrue(await coordinator.async_set_bin_ready(pickup_day, 'Biotonne', True))
                self.assertTrue(overview.extra_state_attributes['abholungen'][0]['bereit'])
                reloaded = SeriesCoordinator(hass, entry, store)
                reloaded.readiness = await reloaded.readiness_store.async_load()
                self.assertTrue(reloaded.is_bin_ready(pickup_day, 'Biotonne'))
                # On pickup day the second collection joins the preview, even
                # though it falls outside the seven-day window.
                now.return_value.date.return_value = pickup_day
                self.assertFalse(await coordinator.async_set_bin_ready(later_day, 'Biotonne', True))
                await coordinator.async_refresh()
                self.assertTrue(await coordinator.async_set_bin_ready(later_day, 'Biotonne', True))
                self.assertTrue(await coordinator.async_set_bin_ready(pickup_day, 'Biotonne', False))
                preview = overview.extra_state_attributes['vorschau']
                self.assertEqual([item['datum'] for item in preview], ['2026-12-02', '2026-12-24'])
                self.assertEqual([item['abholungen'][0]['bereit'] for item in preview], [False, True])
                reloaded.readiness = await reloaded.readiness_store.async_load()
                self.assertTrue(reloaded.is_bin_ready(later_day, 'Biotonne'))
                self.assertFalse(reloaded.is_bin_ready(pickup_day, 'Biotonne'))
                now.return_value.date.return_value = date(2026,12,3)
                self.assertFalse(entities[0].available)
                await coordinator.async_refresh()
                self.assertEqual(entities[0].native_value, later_day)
                self.assertEqual(entities[1].native_value, 21)
                self.assertTrue(overview.extra_state_attributes['abholungen'][0]['bereit'])
                self.assertTrue(await coordinator.async_set_bin_ready(later_day, 'Biotonne', False))
                self.assertFalse(overview.extra_state_attributes['abholungen'][0]['bereit'])
                self.assertFalse(await coordinator.async_set_bin_ready(pickup_day, 'Biotonne', False))
                (next(folder.glob('*.ics'))).write_bytes(b'broken')
                await coordinator.async_refresh()
                self.assertFalse(entities[0].available)
                self.assertIsNone(entities[0].native_value)
            await hass.async_stop(force=True)


if __name__ == '__main__':
    main()
