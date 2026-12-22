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
import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.components import websocket_api
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .core.calendar import CalendarError
from .core.matching import Rule, normalize_title
from .core.schedule import build_schedule
from .core.storage import CalendarStore
from .core.summary import pickup_preview
from .core.window_store import load_window

DOMAIN = 'abfallkalender'
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]
WINDOW_DAYS = 730
NEXT_PICKUP_OVERALL = 'next_pickup_overall'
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
    websocket_api.async_register_command(hass, _async_websocket_set_bin_ready)
    return True


def storage_path(hass, storage_id):
    if str(UUID(storage_id)) != storage_id:
        raise ValueError('Invalid storage ID')
    return Path(hass.config.path('.storage', DOMAIN, storage_id))


def _calendar_lock(hass, entry):
    return hass.data.setdefault(DOMAIN, {}).setdefault(entry.data['storage_id'], asyncio.Lock())


def _readiness_store(hass, entry):
    return Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.readiness')


@websocket_api.websocket_command({
    vol.Required('type'): f'{DOMAIN}/set_bin_ready',
    vol.Required('entity_id'): cv.entity_id,
    vol.Required('date'): cv.date,
    vol.Required('name'): str,
    vol.Required('ready'): bool,
})
@websocket_api.async_response
async def _async_websocket_set_bin_ready(hass, connection, msg):
    entity_id = msg['entity_id']
    if not connection.user.permissions.check_entity(entity_id, POLICY_CONTROL):
        connection.send_error(msg['id'], websocket_api.ERR_UNAUTHORIZED, 'Cannot control this entity')
        return

    entity = er.async_get(hass).async_get(entity_id)
    if entity is None or entity.disabled or entity.domain != Platform.SENSOR or entity.platform != DOMAIN:
        connection.send_error(msg['id'], websocket_api.ERR_NOT_FOUND, 'Calendar overview sensor not found')
        return
    entry = hass.config_entries.async_get_entry(entity.config_entry_id)
    if entry is None or entity.unique_id != f'{entry.entry_id}_{NEXT_PICKUP_OVERALL}':
        connection.send_error(msg['id'], websocket_api.ERR_NOT_FOUND, 'Calendar overview sensor not found')
        return

    async with _calendar_lock(hass, entry):
        if entry.state is not ConfigEntryState.LOADED or not await entry.runtime_data.async_set_bin_ready(
            msg['date'], msg['name'], msg['ready'],
        ):
            connection.send_error(msg['id'], websocket_api.ERR_NOT_FOUND, 'Collection is no longer available')
            return
    connection.send_result(msg['id'])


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
        self.readiness_store = _readiness_store(hass, entry)
        self.readiness: dict[str, list[str]] = {}

    def is_bin_ready(self, day, name):
        return normalize_title(name) in self.readiness.get(day.isoformat(), ())

    async def async_set_bin_ready(self, day, name, ready):
        """Set a mark for a published collection while holding the calendar lock."""
        today = dt_util.now().date()
        if not self.last_update_success or self.data is None or self.data.start != today:
            return False
        collection = pickup_preview(self.data).get(day)
        if collection is None or name not in collection.waste_types:
            return False
        if ready == self.is_bin_ready(day, name):
            return True

        date_key = day.isoformat()
        bins = set(self.readiness.get(date_key, ()))
        if ready:
            bins.add(normalize_title(name))
        else:
            bins.remove(normalize_title(name))
        marks = {key: value for key, value in self.readiness.items() if key >= today.isoformat()}
        if bins:
            marks[date_key] = sorted(bins)
        else:
            del marks[date_key]
        await self.readiness_store.async_save(marks)
        self.readiness = marks
        self.async_update_listeners()
        return True

    def _calculate(self, today):
        rules, self.names = rules_for_store(self.store, today)
        return build_schedule(self.store, today, rules, WINDOW_DAYS)

    async def _async_update_data(self):
        try:
            async with _calendar_lock(self.hass, self.config_entry):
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
        async with _calendar_lock(hass, entry):
            coordinator.readiness = await coordinator.readiness_store.async_load() or {}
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
    async with _calendar_lock(hass, entry):
        await _readiness_store(hass, entry).async_remove()
        await hass.async_add_executor_job(shutil.rmtree, storage_path(hass, entry.data['storage_id']), True)
    await _async_sync_card_resource(hass)
