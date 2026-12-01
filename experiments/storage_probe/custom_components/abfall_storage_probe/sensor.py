"""Expose a count to verify reloading stored calendars in the experiment."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([StoredEventCount(entry)])


class StoredEventCount(SensorEntity):
    _attr_has_entity_name = True
    _attr_name = "Gespeicherte Termine"
    _attr_icon = "mdi:calendar-check"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry):
        self._attr_unique_id = f"{entry.entry_id}_stored_events"
        self._attr_native_value = entry.runtime_data
        self._attr_name = f"{entry.title} gespeicherte Termine"
