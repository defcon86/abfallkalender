"""Temporary, privacy-preserving upload experiment for HA 2026.11.3."""

from pathlib import Path
from typing import Any

from icalendar import Calendar
import probatio

from homeassistant import config_entries
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

DOMAIN = "abfall_upload_probe"
MAX_BYTES = 2 * 1024 * 1024
UPLOAD_SCHEMA = probatio.Schema({probatio.Required("file"): selector.FileSelector(selector.FileSelectorConfig(accept=".ics"))})


def inspect_upload(hass: HomeAssistant, file_id: str) -> int:
    """Consume a temporary upload and return only the number of events."""
    with process_uploaded_file(hass, file_id) as path:
        with Path(path).open("rb") as file:
            data = file.read(MAX_BYTES + 1)
        if not data or len(data) > MAX_BYTES:
            raise ValueError("empty or oversized")
        calendar = Calendar.from_ical(data)
        if calendar.name != "VCALENDAR" or calendar.errors:
            raise ValueError("invalid calendar")
        events = list(calendar.walk("VEVENT"))
        if not events or any(event.errors or "DTSTART" not in event for event in events):
            raise ValueError("invalid or empty events")
        return len(events)


class UploadSteps:
    """Shared form handling for initial and options flow."""

    count: int

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors = {}
        if user_input is not None:
            try:
                self.count = await self.hass.async_add_executor_job(inspect_upload, self.hass, user_input["file"])
            except (ValueError, OSError, UnicodeError, TypeError):
                errors["base"] = "invalid_file"
            else:
                return await self.async_step_preview()
        return self.async_show_form(step_id="user", data_schema=UPLOAD_SCHEMA, errors=errors)

    async def async_step_preview(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(title=self._entry_title(), data={"event_count": self.count})
        return self.async_show_form(step_id="preview", data_schema=probatio.Schema({}), description_placeholders={"count": str(self.count)})


class UploadProbeFlow(UploadSteps, config_entries.ConfigFlow, domain=DOMAIN):
    """Test a file upload during setup."""

    VERSION = 1

    def _entry_title(self) -> str:
        return "Abfallkalender Upload-Test"

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return UploadProbeOptionsFlow()


class UploadProbeOptionsFlow(UploadSteps, config_entries.OptionsFlow):
    """Test a file upload in the options flow."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Start the options flow at the upload form."""
        return await self.async_step_user(user_input)

    def _entry_title(self) -> str:
        return ""
