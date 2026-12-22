"""Experimental date and countdown sensors for a bounded window."""

import hashlib

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import DOMAIN, GRAPHICS, GRAPHICS_URL, NEXT_PICKUP_OVERALL
from .core.matching import normalize_title
from .core.summary import next_pickup, pickup_preview
from .overview import CalendarOverviewEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    added = set()

    def add_new_titles_order_key():
        sensors = []
        for key, name in sorted(coordinator.names.items()):
            identity = hashlib.sha256(key.encode()).hexdigest()
            if identity not in added:
                added.add(identity)
                sensors.extend([PickupSensor(coordinator, entry, identity, name, False), PickupSensor(coordinator, entry, identity, name, True)])
        if sensors:
            async_add_entities(sensors)

    add_new_titles_order_key()
    async_add_entities([NextCalendarPickup(coordinator, entry), NextPickupDisplay(coordinator, entry)])
    entry.async_on_unload(coordinator.async_add_listener(add_new_titles_order_key))


class PickupSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_icon = 'mdi:trash-can-outline'

    def __init__(self, coordinator, entry, identity, name, days):
        super().__init__(coordinator, context=identity)
        self.identity = identity
        self.entry = entry
        self.days = days
        self._attr_unique_id = f'{entry.entry_id}_{identity}_{"days" if days else "date"}'
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, f'{entry.entry_id}_{identity}')}, name=name)
        self._attr_translation_key = 'pickup_days' if days else 'pickup_date'
        if days:
            self._attr_native_unit_of_measurement = 'd'
        else:
            self._attr_device_class = SensorDeviceClass.DATE

    @property
    def entity_picture(self):
        graphic = self.entry.options.get('graphics', {}).get(self.identity)
        if graphic in GRAPHICS:
            return f'{GRAPHICS_URL}/{graphic}.png'
        return None

    @property
    def available(self):
        data = self.coordinator.data
        return super().available and data is not None and data.start == dt_util.now().date()

    @property
    def native_value(self):
        if not self.available:
            return None
        data = self.coordinator.data
        occurrence = data.next_by_waste.get(self.identity)
        if occurrence is None:
            return None
        return (occurrence.day - data.start).days if self.days else occurrence.day


class NextCalendarPickup(CalendarOverviewEntity, SensorEntity):
    """Earliest known collection across all waste types."""

    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, NEXT_PICKUP_OVERALL)
        self.entry = entry

    @property
    def native_value(self):
        if not self.available:
            return None
        return next_pickup(self.coordinator.data)[0]

    @property
    def extra_state_attributes(self):
        if not self.available:
            return None
        schedule = self.coordinator.data
        preview = pickup_preview(schedule)
        groups = {
            day: self._pickups(day, summary.waste_types)
            for day, summary in preview.items() if summary.has_pickup
        }
        attributes = {
            'vorschau': [
                {'datum': day.isoformat(), 'abholungen': pickups}
                for day, pickups in groups.items()
            ],
            'vorschau_unbekannt': [
                day.isoformat() for day, summary in preview.items() if summary.has_pickup is None
            ],
        }
        day, names = next_pickup(schedule)
        if day is None:
            attributes['hinweis'] = self._text('unknown_schedule')
        else:
            attributes['abfallarten'] = list(names)
            attributes['abholungen'] = groups[day]
        return attributes

    def _pickups(self, day, names):
        graphics = self.entry.options.get('graphics', {})
        pickups = []
        for name in names:
            identity = hashlib.sha256(normalize_title(name).encode()).hexdigest()
            graphic = graphics.get(identity)
            image = f'{GRAPHICS_URL}/small_{graphic}.png' if graphic in GRAPHICS else None
            pickups.append({
                'name': name,
                'bild': image,
                'bereit': self.coordinator.is_bin_ready(day, name),
            })
        return pickups


class NextPickupDisplay(CalendarOverviewEntity, SensorEntity):
    """Display a relative label or a formatted date for the next pickup."""

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, 'next_pickup_display')

    @property
    def entity_picture(self):
        if not self.available:
            return None
        day, _ = next_pickup(self.coordinator.data)
        if day is None:
            return None
        soon = (day - self.coordinator.data.start).days in (0, 1)
        return f'{GRAPHICS_URL}/calendar_{"soon" if soon else "normal"}.svg'

    @property
    def native_value(self):
        if not self.available:
            return None
        day, _ = next_pickup(self.coordinator.data)
        if day is None:
            return None
        days = (day - self.coordinator.data.start).days
        if days == 0:
            return self._text('today')
        if days == 1:
            return self._text('tomorrow')
        return day.strftime(self._text('display_date_format'))

    @property
    def extra_state_attributes(self):
        if not self.available:
            return None
        day, names = next_pickup(self.coordinator.data)
        if day is None:
            return {'hinweis': self._text('unknown_schedule')}
        return {
            'abholdatum': day.isoformat(),
            'abfallarten': list(names),
            'hervorheben': (day - self.coordinator.data.start).days in (0, 1),
        }
