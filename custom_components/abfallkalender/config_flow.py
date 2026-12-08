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


def file_choices(hass, storage_id, today):
    """Describe stored files using the same bounded evaluation as the integration."""
    target = storage_path(hass, storage_id)
    store = CalendarStore(target, ZoneInfo(hass.config.time_zone))
    choices = []
    for identifier in store.files():
        path = target / f'{identifier}.ics'
        with path.open('rb') as file:
            data = file.read(MAX_BYTES + 1)
        fingerprint = file_hash(path)
        try:
            occurrences = parse_window(data, store.local_tz, today, today + timedelta(days=WINDOW_DAYS))
        except (ValueError, UnicodeError, TypeError):
            description = 'nicht lesbar'
        else:
            if occurrences:
                first, last = occurrences[0].day, occurrences[-1].day
                description = f'{first:%d.%m.%Y}–{last:%d.%m.%Y}, {len(occurrences)} Termine'
            else:
                description = 'keine Termine im Zeitfenster'
        choices.append((identifier, fingerprint, f'{identifier[:8]} · {description}'))
    return choices


def file_hash(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def save_candidate(hass, storage_id, candidate, today, replace_id=None, expected_hash=None):
    """Validate all files in a private-local staging directory before atomic commit."""
    target = storage_path(hass, storage_id)
    created = not target.exists()
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    store = CalendarStore(target, ZoneInfo(hass.config.time_zone))
    identifier = str(uuid4()) if replace_id is None else replace_id
    try:
        if replace_id is not None:
            if replace_id not in store.files():
                raise ValueError('Kalenderdatei nicht gefunden')
            if expected_hash is None or file_hash(target / f'{replace_id}.ics') != expected_hash:
                raise ValueError('Kalenderdatei wurde zwischenzeitlich geändert')
        with tempfile.TemporaryDirectory(prefix='.stage-', dir=target) as tmp:
            stage = Path(tmp)
            for existing in store.files():
                if existing != replace_id:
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


def remove_file(hass, storage_id, identifier, expected_hash, today):
    """Validate the remaining set before removing a previously selected file."""
    target = storage_path(hass, storage_id)
    store = CalendarStore(target, ZoneInfo(hass.config.time_zone))
    files = store.files()
    if identifier not in files:
        raise ValueError('Kalenderdatei nicht gefunden')
    if len(files) <= 1:
        raise ValueError('Die letzte Kalenderdatei kann nicht entfernt werden')
    path = target / f'{identifier}.ics'
    if file_hash(path) != expected_hash:
        raise ValueError('Kalenderdatei wurde zwischenzeitlich geändert')
    with tempfile.TemporaryDirectory(prefix='.stage-', dir=target) as tmp:
        stage = Path(tmp)
        for existing in files:
            if existing != identifier:
                shutil.copyfile(target / f'{existing}.ics', stage / f'{existing}.ics')
        load_window(CalendarStore(stage, store.local_tz), today, today + timedelta(days=WINDOW_DAYS))
    path.unlink()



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
        return self.async_show_menu(step_id='init', menu_options=['user', 'replace_file', 'remove_file', 'graphics'])

    async def _select_file(self, step_id, user_input):
        if user_input is not None:
            selected = user_input['calendar_file']
            match = next((choice for choice in self._file_choices if choice[0] == selected), None)
            if match is None:
                return self.async_abort(reason='file_changed')
            self.selected_id, self.expected_hash, self.selected_label = match
            if step_id == 'replace_file':
                self.replace_id = self.selected_id
                return await self.async_step_replacement()
            return await self.async_step_remove_confirm()
        try:
            locks = self.hass.data.setdefault(DOMAIN, {})
            async with locks.setdefault(self.storage_id, asyncio.Lock()):
                self._file_choices = await self.hass.async_add_executor_job(file_choices, self.hass, self.storage_id, dt_util.now().date())
        except (ValueError, OSError):
            return self.async_abort(reason='files_unavailable')
        if not self._file_choices:
            return self.async_abort(reason='no_files')
        if step_id == 'remove_file' and len(self._file_choices) == 1:
            return self.async_abort(reason='last_file')
        choices = [selector.SelectOptionDict(value=ident, label=label) for ident, _, label in self._file_choices]
        schema = probatio.Schema({probatio.Required('calendar_file'): selector.SelectSelector(selector.SelectSelectorConfig(options=choices, mode=selector.SelectSelectorMode.DROPDOWN))})
        return self.async_show_form(step_id=step_id, data_schema=schema)

    async def async_step_replace_file(self, user_input=None):
        return await self._select_file('replace_file', user_input)

    async def async_step_remove_file(self, user_input=None):
        return await self._select_file('remove_file', user_input)

    async def async_step_replacement(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                self.candidate, self.count = await self.hass.async_add_executor_job(read_upload, self.hass, user_input['file'], dt_util.now().date())
            except (ValueError, OSError, UnicodeError, TypeError):
                errors['base'] = 'invalid_file'
            else:
                return await self.async_step_replace_preview()
        return self.async_show_form(step_id='replacement', data_schema=SCHEMA, errors=errors, description_placeholders={'file': self.selected_label})

    async def async_step_replace_preview(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                locks = self.hass.data.setdefault(DOMAIN, {})
                async with locks.setdefault(self.storage_id, asyncio.Lock()):
                    await self.hass.async_add_executor_job(save_candidate, self.hass, self.storage_id, self.candidate, dt_util.now().date(), self.replace_id, self.expected_hash)
            except (ValueError, OSError):
                errors['base'] = 'replace_failed'
            else:
                return self.finish()
        return self.async_show_form(step_id='replace_preview', data_schema=probatio.Schema({}), errors=errors, description_placeholders={'file': self.selected_label, 'count': str(self.count)})

    async def async_step_remove_confirm(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                locks = self.hass.data.setdefault(DOMAIN, {})
                async with locks.setdefault(self.storage_id, asyncio.Lock()):
                    await self.hass.async_add_executor_job(remove_file, self.hass, self.storage_id, self.selected_id, self.expected_hash, dt_util.now().date())
            except (ValueError, OSError):
                errors['base'] = 'remove_failed'
            else:
                return self.finish()
        return self.async_show_form(step_id='remove_confirm', data_schema=probatio.Schema({}), errors=errors, description_placeholders={'file': self.selected_label})

    async def async_step_graphics(self, user_input=None):
        if user_input is None:
            return self._show_graphics()

        valid_graphics = ('none', *GRAPHICS)
        if not user_input.keys() <= self._graphic_fields.keys() or any(
            graphic not in valid_graphics for graphic in user_input.values()
        ):
            return self.async_abort(reason='invalid_graphic')

        options = self.config_entry.options
        graphics = dict(options.get('graphics', {}))
        for field, graphic in user_input.items():
            if graphic == self._initial_graphics[field]:
                continue
            identity = self._graphic_fields[field]
            if graphic == 'none':
                graphics.pop(identity, None)
            else:
                graphics[identity] = graphic
        return self.async_create_entry(title='', data={**options, 'graphics': graphics})

    def _show_graphics(self):
        names = self.config_entry.runtime_data.names
        if not names:
            return self.async_abort(reason='no_titles')

        # Home Assistant uses the field name as the label for dynamic fields.
        self._graphic_fields = {
            f'„{name}“': hashlib.sha256(key.encode()).hexdigest()
            for key, name in sorted(names.items())
        }
        saved = self.config_entry.options.get('graphics', {})
        self._initial_graphics = {}
        choices = [selector.SelectOptionDict(value='none', label='Keine Grafik')]
        choices.extend(selector.SelectOptionDict(value=key, label=label) for key, label in GRAPHICS.items())
        graphic_selector = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=choices, mode=selector.SelectSelectorMode.DROPDOWN, translation_key='bin_graphic'
            )
        )
        schema = {}
        for field, identity in self._graphic_fields.items():
            graphic = saved.get(identity)
            self._initial_graphics[field] = graphic if graphic in GRAPHICS else 'none'
            schema[probatio.Required(field, default=self._initial_graphics[field])] = graphic_selector
        return self.async_show_form(step_id='graphics', data_schema=probatio.Schema(schema), last_step=True)

    def finish(self):
        return self.async_create_entry(title='', data={**self.config_entry.options, 'revision': str(uuid4())})
