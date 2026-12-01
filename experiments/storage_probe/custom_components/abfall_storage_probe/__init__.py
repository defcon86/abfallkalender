"""Experimental persistent calendar store; not the final integration."""

from pathlib import Path
import shutil

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.util import dt as dt_util

from .core.storage import CalendarStore

DOMAIN = "abfall_storage_probe"
PLATFORMS = [Platform.SENSOR]


def storage_path(hass: HomeAssistant, storage_id: str) -> Path:
    from uuid import UUID

    if str(UUID(storage_id)) != storage_id:
        raise ValueError("Invalid storage ID")
    return Path(hass.config.path(".storage", DOMAIN, storage_id))


def load_count(hass: HomeAssistant, storage_id: str) -> int:
    store = CalendarStore(storage_path(hass, storage_id), dt_util.get_time_zone(hass.config.time_zone))
    if not store.files():
        raise ValueError("No stored calendar files")
    return len(store.all_pickups())


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    try:
        entry.runtime_data = await hass.async_add_executor_job(load_count, hass, entry.data["storage_id"])
    except (ValueError, OSError, KeyError) as err:
        raise ConfigEntryNotReady("Stored calendars could not be loaded") from err
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    path = storage_path(hass, entry.data["storage_id"])
    await hass.async_add_executor_job(shutil.rmtree, path, True)
