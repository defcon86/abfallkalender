"""Calendar-level today and tomorrow collection indicators."""

from datetime import timedelta

from homeassistant.components.binary_sensor import BinarySensorEntity

from .core.summary import pickup_on
from .overview import CalendarOverviewEntity, UNKNOWN_HINT


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([
        PickupDaySensor(coordinator, entry, 0),
        PickupDaySensor(coordinator, entry, 1),
    ])


class PickupDaySensor(CalendarOverviewEntity, BinarySensorEntity):
    """Report whether a collection is known for the relevant day."""

    def __init__(self, coordinator, entry, offset):
        super().__init__(coordinator, entry, 'pickup_today' if offset == 0 else 'pickup_tomorrow')
        self.offset = offset
        self._attr_name = 'Abholung heute' if offset == 0 else 'Abholung morgen'

    def _summary(self):
        return pickup_on(self.coordinator.data, self.coordinator.data.start + timedelta(days=self.offset))

    @property
    def is_on(self):
        if not self.available:
            return None
        return self._summary().has_pickup

    @property
    def extra_state_attributes(self):
        if not self.available:
            return None
        result = self._summary()
        return {'abfallarten': list(result.waste_types)} if result.has_pickup is not None else {'hinweis': UNKNOWN_HINT}
