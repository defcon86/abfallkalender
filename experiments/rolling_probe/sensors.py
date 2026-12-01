"""Experimental HA sensors for a safe rolling calendar snapshot."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.util import dt as dt_util
from homeassistant.helpers.update_coordinator import CoordinatorEntity


class RollingPickupSensor(CoordinatorEntity, SensorEntity):
    """Prevent stale dates when a refresh fails or the snapshot is from yesterday."""

    _attr_has_entity_name = True
    _attr_icon = 'mdi:trash-can-outline'

    def __init__(self, coordinator, entry_id, waste_id, name, days):
        super().__init__(coordinator, context=waste_id)
        self.waste_id = waste_id
        self.days = days
        self._attr_unique_id = f'{entry_id}_{waste_id}_{"days" if days else "date"}'
        self._attr_name = f'{name} {"Tage bis Abholung" if days else "nächste Abholung"}'
        if days:
            self._attr_native_unit_of_measurement = 'd'
        else:
            self._attr_device_class = SensorDeviceClass.DATE

    @property
    def available(self):
        snapshot = self.coordinator.data
        return super().available and snapshot is not None and snapshot.start == dt_util.now().date()

    @property
    def native_value(self):
        if not self.available:
            return None
        snapshot = self.coordinator.data
        pickup = snapshot.next_by_waste.get(self.waste_id)
        if pickup is None:
            return None
        return (pickup.day - snapshot.start).days if self.days else pickup.day
