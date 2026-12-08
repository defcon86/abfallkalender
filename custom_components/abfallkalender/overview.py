"""Shared calendar-level device and availability for overview entities."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import DOMAIN

class CalendarOverviewEntity(CoordinatorEntity):
    """Represent data for one configured calendar."""

    _attr_has_entity_name = True
    _attr_icon = 'mdi:trash-can-outline'

    def __init__(self, coordinator, entry, suffix):
        super().__init__(coordinator)
        self._attr_unique_id = f'{entry.entry_id}_{suffix}'
        self._attr_translation_key = suffix
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f'{entry.entry_id}_calendar')},
            name=entry.title,
        )

    def _text(self, key: str) -> str:
        return self.coordinator.texts[f'component.{DOMAIN}.common.{key}']

    @property
    def available(self):
        data = self.coordinator.data
        return super().available and data is not None and data.start == dt_util.now().date()
