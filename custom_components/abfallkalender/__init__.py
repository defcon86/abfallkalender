"""Waste collection calendar integration."""

import asyncio
import hashlib
import logging
import shutil
from pathlib import Path
from unicodedata import normalize
from urllib.parse import urlsplit
from uuid import UUID

from aiohttp import web
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .core.calendar import CalendarError
from .core.matching import Rule
from .core.schedule import build_schedule
from .core.storage import CalendarStore
from .core.window_store import load_window

DOMAIN = 'abfallkalender'
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]
WINDOW_DAYS = 730
CARD_URL = '/abfallkalender/abfallkalender-card.js'
_MANAGED_CARD_URL = f'{CARD_URL}?managed_by=abfallkalender'
GRAPHICS_URL = '/abfallkalender/graphics'
GRAPHICS = (
    'black', 'blue', 'brown', 'brown_black', 'green', 'green_black', 'orange', 'red', 'yellow',
    'yellow_black',
)


class DashboardCardView(HomeAssistantView):
    """Redirect the stable resource URL to the current module revision."""

    url = CARD_URL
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


def _is_card_url(url: str) -> bool:
    try:
        return urlsplit(url).path == CARD_URL
    except ValueError:
        return False


async def _async_sync_card_resource(hass: HomeAssistant) -> None:
    """Keep the shared module registered while the integration has entries."""
    lovelace = hass.data.get(LOVELACE_DATA)
    if lovelace is None or not isinstance(lovelace.resources, ResourceStorageCollection):
        return
    resources = lovelace.resources
    lock = hass.data.setdefault(DOMAIN, {}).setdefault('card_resource_lock', asyncio.Lock())
    try:
        async with lock:
            if not resources.loaded:
                await resources.async_load()
                resources.loaded = True

            extra_modules = hass.data.get(DATA_EXTRA_MODULE_URL)
            already_loaded = extra_modules is not None and any(map(_is_card_url, extra_modules.urls))
            managed_id = None
            for resource in resources.async_items():
                if resource['type'] == 'module' and _is_card_url(resource['url']):
                    if resource['url'] == _MANAGED_CARD_URL:
                        managed_id = resource['id']
                    else:
                        already_loaded = True

            needs_resource = not already_loaded and bool(
                hass.config_entries.async_entries(DOMAIN, include_ignore=False)
            )
            if needs_resource and managed_id is None:
                await resources.async_create_item({'res_type': 'module', 'url': _MANAGED_CARD_URL})
            elif not needs_resource and managed_id is not None:
                await resources.async_delete_item(managed_id)
    except (HomeAssistantError, OSError):
        _LOGGER.warning(
            'Die Dashboard-Ressource für Abfallkalender konnte nicht aktualisiert werden',
            exc_info=True,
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
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=None)
        self.store = store
        self.names = {}
        self.texts: dict[str, str] = {}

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
            raise UpdateFailed(
                'Calendar data could not be updated',
                translation_domain=DOMAIN,
                translation_key='calendar_update_failed',
            ) from err


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    try:
        store = CalendarStore(storage_path(hass, entry.data['storage_id']), dt_util.get_time_zone(hass.config.time_zone))
        coordinator = SeriesCoordinator(hass, entry, store)
        coordinator.texts = await async_get_translations(hass, hass.config.language, 'common', [DOMAIN])
        await coordinator.async_config_entry_first_refresh()
    except (ValueError, KeyError) as err:
        raise ConfigEntryNotReady(
            'Stored calendar files could not be loaded',
            translation_domain=DOMAIN,
            translation_key='calendar_load_failed',
        ) from err
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    @callback
    def refresh_at_midnight(now):
        hass.async_create_task(coordinator.async_request_refresh())

    entry.async_on_unload(async_track_time_change(hass, refresh_at_midnight, hour=0, minute=0, second=0))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_sync_card_resource(hass)
    return True


async def _async_update_listener(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass, entry):
    await hass.async_add_executor_job(shutil.rmtree, storage_path(hass, entry.data['storage_id']), True)
    await _async_sync_card_resource(hass)
