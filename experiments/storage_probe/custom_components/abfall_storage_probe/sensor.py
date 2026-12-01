"""Experimental sensors grouped by normalized event title."""

from collections import defaultdict
from hashlib import sha256
from unicodedata import normalize

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util


def title_key(title):
    return normalize("NFC", title.strip()).casefold()


async def async_setup_entry(hass, entry, async_add_entities):
    groups = defaultdict(list)
    for pickup in entry.runtime_data:
        groups[title_key(pickup.title)].append(pickup)
    sensors = [StoredEventCount(entry)]
    for key, pickups in sorted(groups.items()):
        name = sorted(p.title for p in pickups)[0]
        sensors.extend([PickupSensor(entry, key, name, pickups, False), PickupSensor(entry, key, name, pickups, True)])
    async_add_entities(sensors)


class StoredEventCount(SensorEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:calendar-check"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry):
        self._attr_unique_id = f"{entry.entry_id}_stored_events"
        self._attr_native_value = len(entry.runtime_data)
        self._attr_name = f"{entry.title} gespeicherte Termine"


class PickupSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:trash-can-outline"

    def __init__(self, entry, key, name, pickups, days):
        self._days = days
        self._dates = sorted(p.day for p in pickups)
        identity = sha256(key.encode("utf-8")).hexdigest()
        self._attr_unique_id = f"{entry.entry_id}_{identity}_{'days' if days else 'date'}"
        self._attr_name = f"{entry.title} {name} {'Tage bis Abholung' if days else 'nächste Abholung'}"
        if days:
            self._attr_native_unit_of_measurement = "d"
        else:
            self._attr_device_class = SensorDeviceClass.DATE

    @property
    def native_value(self):
        today = dt_util.now().date()
        next_day = next((day for day in self._dates if day >= today), None)
        if next_day is None:
            return None
        return (next_day - today).days if self._days else next_day

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_track_time_change(self.hass, self._midnight, hour=0, minute=0, second=0))

    def _midnight(self, now):
        self.async_write_ha_state()
