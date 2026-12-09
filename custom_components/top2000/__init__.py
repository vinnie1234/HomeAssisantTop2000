from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .api import Top2000Api
from .const import DOMAIN, SIGNAL_READY
from .coordinator import Top2000ChartCoordinator, Top2000NowPlayingCoordinator
from .runtime import Top2000Runtime
from .track_history import TrackHistoryService
from .vote_book import VoteBook, async_remove_stored_votes
from .websocket import async_register_websocket

PLATFORMS = [Platform.MEDIA_PLAYER, Platform.SENSOR]

WWW_URL = f"/{DOMAIN}"
WWW_PATH = Path(__file__).parent / "www"
CARD_FILE = "top2000-card.js"
FRONTEND_REGISTERED = f"{DOMAIN}_frontend_registered"


def _card_version() -> int:
    return int((WWW_PATH / CARD_FILE).stat().st_mtime)


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Serve the card and load it in the frontend, once per run."""
    if hass.data.get(FRONTEND_REGISTERED):
        return
    await hass.http.async_register_static_paths([StaticPathConfig(WWW_URL, str(WWW_PATH), cache_headers=False)])
    version = await hass.async_add_executor_job(_card_version)
    # The version in the URL makes browsers pick up a new card after an update
    add_extra_js_url(hass, f"{WWW_URL}/{CARD_FILE}?v={version}")
    async_register_websocket(hass)
    hass.data[FRONTEND_REGISTERED] = True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    api = Top2000Api(async_get_clientsession(hass))
    chart = Top2000ChartCoordinator(hass, entry, api)
    now_playing = Top2000NowPlayingCoordinator(hass, entry, api, chart)

    # Home Assistant tries again later when nporadio2.nl is not reachable yet (ConfigEntryNotReady)
    await chart.async_config_entry_first_refresh()
    await now_playing.async_config_entry_first_refresh()

    votes = VoteBook(hass, chart)
    await votes.async_load()

    entry.runtime_data = Top2000Runtime(
        chart=chart, now_playing=now_playing, history=TrackHistoryService(api), votes=votes
    )
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    await _async_register_frontend(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    async_dispatcher_send(hass, SIGNAL_READY)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """The integration is removed, not only reloaded: its votes go with it."""
    await async_remove_stored_votes(hass)


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
