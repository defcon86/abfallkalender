"""Test confirmed, persistent imports with independent calendar files."""

import asyncio
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

import probatio
from homeassistant import config_entries
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from . import DOMAIN, storage_path
from .core.calendar import MAX_BYTES
from .core.storage import CalendarStore, preview

UPLOAD_SCHEMA = probatio.Schema({probatio.Required("file"): selector.FileSelector(selector.FileSelectorConfig(accept=".ics"))})


def read_upload(hass: HomeAssistant, file_id: str, tz: str):
    """Consume the temporary file; retain only a bounded candidate in memory."""
    with process_uploaded_file(hass, file_id) as path:
        with path.open("rb") as file:
            data = file.read(MAX_BYTES + 1)
    return preview(data, ZoneInfo(tz))


def save_candidate(hass: HomeAssistant, storage_id: str, candidate, tz: str):
    """Persist only after confirmation, without using the client filename."""
    store = CalendarStore(storage_path(hass, storage_id), ZoneInfo(tz))
    store.save(candidate)


class UploadSteps:
    candidate: Any

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                self.candidate = await self.hass.async_add_executor_job(read_upload, self.hass, user_input["file"], self.hass.config.time_zone)
            except (ValueError, OSError, UnicodeError, TypeError):
                errors["base"] = "invalid_file"
            else:
                return await self.async_step_preview()
        return self.async_show_form(step_id="user", data_schema=UPLOAD_SCHEMA, errors=errors)

    async def async_step_preview(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                locks = self.hass.data.setdefault(DOMAIN, {})
                lock = locks.setdefault(self.storage_id, asyncio.Lock())
                async with lock:
                    await self.hass.async_add_executor_job(save_candidate, self.hass, self.storage_id, self.candidate, self.hass.config.time_zone)
            except (ValueError, OSError):
                errors["base"] = "save_failed"
            else:
                return self.finish()
        return self.async_show_form(step_id="preview", data_schema=probatio.Schema({}), errors=errors, description_placeholders={"count": str(len(self.candidate.pickups))})


class StorageFlow(UploadSteps, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.storage_id = str(uuid4())

    def finish(self):
        return self.async_create_entry(title="Abfallkalender Speicher-Test", data={"storage_id": self.storage_id})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return StorageOptionsFlow()


class StorageOptionsFlow(UploadSteps, config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        self.storage_id = self.config_entry.data["storage_id"]
        return await self.async_step_user(user_input)

    def finish(self):
        return self.async_create_entry(title="", data={"revision": str(uuid4())})
