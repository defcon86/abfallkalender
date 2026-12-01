"""Isolated experiment: rolling, fail-bound HA failure window scheduling.

This is not registered as installed with Home Assistant. The active storage
prototype continues using its own code.
"""

import logging

from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from waste_collection_core.calendar import CalendarError
from waste_collection_core.schedule import build_schedule


class RollingCoordinator(DataUpdateCoordinator):
    """Recalculate a bounded snapshot in the executor when asked to refresh."""

    def __init__(self, hass, store, rules, days=730, entry=None):
        super().__init__(hass, logging.getLogger(__name__), name='abfallkalender_rolling_probe', config_entry=entry, update_interval=None)
        self.store = store
        self.rules = rules
        self.days = days

    async def _async_update_data(self):
        try:
            return await self.hass.async_add_executor_job(build_schedule, self.store, dt_util.now().date(), self.rules, self.days)
        except (CalendarError, OSError) as err:
            raise UpdateFailed('Kalenderdaten konnten nicht aktualisiert werden') from err

    @callback
    def async_schedule_midnight(self):
        """Schedule a refresh at local midnight; caller must unsubscribe on unload."""
        @callback
        def refresh(_now):
            self.hass.async_create_task(self.async_request_refresh())

        return async_track_time_change(self.hass, refresh, hour=0, minute=0, second=0)
