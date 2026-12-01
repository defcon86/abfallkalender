"""Upload experiment calendar files for the isolated rolling-window probe."""

import asyncio
import hashlib
import os
import shutil
import tempfile
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

import probatio
from homeassistant import config_entries
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from . import DOMAIN, GRAPHICS, WINDOW_DAYS, storage_path
from .core.calendar import MAX_BYTES
from .core.calendar_window import parse_window
from .core.storage import CalendarStore
from .core.window_store import load_window

SCHEMA = probatio.Schema({probatio.Required('file'): selector.FileSelector(selector.FileSelectorConfig(accept='.ics'))})


def read_upload(hass, file_id, today):
    with process_uploaded_file(hass, file_id) as path:
        with path.open('rb') as file:
            data = file.read(MAX_BYTES + 1)
    results = parse_window(data, ZoneInfo(hass.config.time_zone), today, today + timedelta(days=WINDOW_DAYS))
    return data, len(results)


def save_candidate(hass, storage_id, candidate, today):
    """Validate all files in a private-local staging directory before atomic commit."""
    target = storage_path(hass, storage_id)
    created = not target.exists()
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    identifier = str(uuid4())
    try:
        with tempfile.TemporaryDirectory(prefix='.stage-', dir=target) as tmp:
            stage = Path(tmp)
            store = CalendarStore(target, ZoneInfo(hass.config.time_zone))
            for existing in store.files():
                shutil.copyfile(target / f'{existing}.ics', stage / f'{existing}.ics')
            candidate_path = stage / f'{identifier}.ics'
            candidate_path.write_bytes(candidate)
            load_window(CalendarStore(stage, store.local_tz), today, today + timedelta(days=WINDOW_DAYS))
            with candidate_path.open('rb') as file:
                os.fsync(file.fileno())
            os.replace(candidate_path, target / f'{identifier}.ics')
    except BaseException:
        if created:
            try:
                target.rmdir()
            except OSError:
                pass
        raise



class UploadSteps:
    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                self.candidate, self.count = await self.hass.async_add_executor_job(read_upload, self.hass, user_input['file'], dt_util.now().date())
            except (ValueError, OSError, UnicodeError, TypeError):
                errors['base'] = 'invalid_file'
            else:
                return await self.async_step_preview()
        return self.async_show_form(step_id='user', data_schema=SCHEMA, errors=errors)

    async def async_step_preview(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                locks = self.hass.data.setdefault(DOMAIN, {})
                lock = locks.setdefault(self.storage_id, asyncio.Lock())
                async with lock:
                    await self.hass.async_add_executor_job(save_candidate, self.hass, self.storage_id, self.candidate, dt_util.now().date())
            except (ValueError, OSError):
                errors['base'] = 'save_failed'
            else:
                return self.finish()
        return self.async_show_form(step_id='preview', data_schema=probatio.Schema({}), errors=errors, description_placeholders={'count': str(self.count)})


class SeriesFlow(UploadSteps, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.storage_id = str(uuid4())

    def finish(self):
        return self.async_create_entry(title='Abfallkalender', data={'storage_id': self.storage_id})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return SeriesOptionsFlow()


class SeriesOptionsFlow(UploadSteps, config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        self.storage_id = self.config_entry.data['storage_id']
        return self.async_show_menu(step_id='init', menu_options=['user', 'graphic_title'])

    async def async_step_graphic_title(self, user_input=None):
        if user_input is not None:
            self.graphic_identity = user_input['title']
            return await self.async_step_graphic()
        names = self.config_entry.runtime_data.names
        choices = [selector.SelectOptionDict(value=hashlib.sha256(key.encode()).hexdigest(), label=name)
                   for key, name in sorted(names.items())]
        if not choices:
            return self.async_abort(reason='no_titles')
        schema = probatio.Schema({probatio.Required('title'): selector.SelectSelector(
            selector.SelectSelectorConfig(options=choices, mode=selector.SelectSelectorMode.DROPDOWN))})
        return self.async_show_form(step_id='graphic_title', data_schema=schema)

    async def async_step_graphic(self, user_input=None):
        graphics = dict(self.config_entry.options.get('graphics', {}))
        if user_input is not None:
            graphic = user_input['graphic']
            if graphic == 'none':
                graphics.pop(self.graphic_identity, None)
            elif graphic in GRAPHICS:
                graphics[self.graphic_identity] = graphic
            else:
                return self.async_abort(reason='invalid_graphic')
            return self.async_create_entry(title='', data={**self.config_entry.options, 'graphics': graphics})
        choices = [selector.SelectOptionDict(value='none', label='Keine Grafik')]
        choices.extend(selector.SelectOptionDict(value=key, label=label) for key, label in GRAPHICS.items())
        schema = probatio.Schema({probatio.Required('graphic', default=graphics.get(self.graphic_identity, 'none')):
            selector.SelectSelector(selector.SelectSelectorConfig(options=choices, mode=selector.SelectSelectorMode.DROPDOWN))})
        return self.async_show_form(step_id='graphic', data_schema=schema)

    def finish(self):
        return self.async_create_entry(title='', data={**self.config_entry.options, 'revision': str(uuid4())})
