"""Early test integration; not a production release."""

import asyncio
import hashlib
import logging
import shutil
from pathlib import Path
from unicodedata import normalize
from uuid import UUID

from aiohttp import web
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .core.calendar import CalendarError
from .core.matching import Rule
from .core.schedule import build_schedule
from .core.storage import CalendarStore
from .core.window_store import load_window

DOMAIN = 'abfallkalender'
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]
WINDOW_DAYS = 730
GRAPHICS_URL = '/abfallkalender/graphics'
GRAPHICS = {
    'black': 'Schwarz', 'blue': 'Blau', 'brown': 'Braun',
    'brown_black': 'Braun / Schwarz', 'green': 'Grün',
    'green_black': 'Grün / Schwarz', 'orange': 'Orange', 'red': 'Rot', 'yellow': 'Gelb',
    'yellow_black': 'Gelb / Schwarz',
}


class DashboardCardView(HomeAssistantView):
    """Redirect the stable resource URL to the current module revision."""

    url = '/abfallkalender/abfallkalender-card.js'
    name = 'abfallkalender:dashboard-card'
    requires_auth = False
    _module_path = Path(__file__).with_name('abfallkalender-card.js')

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    async def get(self, request: web.Request) -> web.Response:
        try:
            module = await self._hass.async_add_executor_job(self._module_path.read_bytes)
        except FileNotFoundError as err:
            raise web.HTTPNotFound() from err
        revision = hashlib.sha256(module).hexdigest()
        if request.query.get('rev') != revision:
            raise web.HTTPFound(
                location=f'{self.url}?rev={revision}',
                headers={'Cache-Control': 'no-store'},
            )
        return web.Response(
            body=module,
            content_type='text/javascript',
            charset='utf-8',
            headers={'Cache-Control': 'public, max-age=31536000, immutable'},
        )


async def async_setup(hass, config):
    await hass.http.async_register_static_paths([
        StaticPathConfig(GRAPHICS_URL, str(Path(__file__).parent / 'graphics'), True),
    ])
    hass.http.register_view(DashboardCardView(hass))
    return True


def storage_path(hass, storage_id):
    if str(UUID(storage_id)) != storage_id:
        raise ValueError('Invalid storage ID')
    return Path(hass.config.path('.storage', DOMAIN, storage_id))


def rules_for_store(store, today):
    """Use only titles within the bounded window; do not infer beyond it."""
    from datetime import timedelta
    occurrences = load_window(store, today, today + timedelta(days=WINDOW_DAYS))
    # Titles are taken from the window only; a daily refresh discovers newly
    # appearing titles; the sensor platform adds their entities on update.
    names = {normalize('NFC', e.title.strip()).casefold(): e.title for e in occurrences}
    rules = []
    for key, name in sorted(names.items()):
        identity = hashlib.sha256(key.encode()).hexdigest()
        rules.append(Rule(identity, 'exact', name))
    return rules, names


class SeriesCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, store):
        super().__init__(hass, logging.getLogger(__name__), config_entry=entry, name=DOMAIN, update_interval=None)
        self.store = store
        self.names = {}

    def _calculate(self, today):
        rules, self.names = rules_for_store(self.store, today)
        return build_schedule(self.store, today, rules, WINDOW_DAYS)

    async def _async_update_data(self):
        try:
            locks = self.hass.data.setdefault(DOMAIN, {})
            lock = locks.setdefault(self.config_entry.data['storage_id'], asyncio.Lock())
            async with lock:
                return await self.hass.async_add_executor_job(self._calculate, dt_util.now().date())
        except (CalendarError, OSError, ValueError) as err:
            raise UpdateFailed('Kalenderdaten konnten nicht aktualisiert werden') from err


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    try:
        store = CalendarStore(storage_path(hass, entry.data['storage_id']), dt_util.get_time_zone(hass.config.time_zone))
        coordinator = SeriesCoordinator(hass, entry, store)
        await coordinator.async_config_entry_first_refresh()
    except (ValueError, KeyError) as err:
        raise ConfigEntryNotReady('Gespeicherte Kalender konnten nicht geladen werden') from err
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    @callback
    def refresh_at_midnight(now):
        hass.async_create_task(coordinator.async_request_refresh())

    entry.async_on_unload(async_track_time_change(hass, refresh_at_midnight, hour=0, minute=0, second=0))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass, entry):
    await hass.async_add_executor_job(shutil.rmtree, storage_path(hass, entry.data['storage_id']), True)
