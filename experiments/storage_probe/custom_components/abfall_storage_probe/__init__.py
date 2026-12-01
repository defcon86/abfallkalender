"""Experimental storage integration, not intended for production."""

import shutil
from pathlib import Path
from uuid import UUID

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

DOMAIN = "abfall_storage_probe"


def storage_path(hass: HomeAssistant, storage_id: str) -> Path:
    """Use only canonical generated identifiers for paths."""
    if str(UUID(storage_id)) != storage_id:
        raise ValueError("Invalid storage ID")
    return Path(hass.config.path(".storage", DOMAIN, storage_id))


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    path = storage_path(hass, entry.data["storage_id"])
    await hass.async_add_executor_job(shutil.rmtree, path, True)
