from datetime import timedelta

import aiohttp
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.top2000.const import CHART_REFRESH_INTERVAL

from .common import (
    DEFAULT_SECONDS_PLAYED,
    LAST_YEAR,
    THIS_YEAR,
    TRACK_SECONDS,
    entity_id,
    mock_nporadio2,
    played_tracks_at,
    setup_integration,
)


async def test_media_player_shows_what_is_playing(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)

    entry = await setup_integration(hass)

    assert entry.state is ConfigEntryState.LOADED
    player = hass.states.get(entity_id(hass, entry, "media_player", "now_playing"))
    assert player.state == "playing"
    assert player.attributes["media_title"] == "History Repeating"
    assert player.attributes["media_artist"] == "Propellerheads ft. Shirley Bassey"
    assert player.attributes["media_duration"] == TRACK_SECONDS
    assert player.attributes["media_position"] == DEFAULT_SECONDS_PLAYED
    assert player.attributes["top2000_position"] is None  # it is not in the chart
    # The cover is loaded from the site of the radio itself, not through Home Assistant
    assert player.attributes["entity_picture"].startswith("https://npo-artistdb.b-cdn.net/images/")


async def test_edition_sensor_shows_the_loaded_edition(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))  # this year's edition is not published yet

    entry = await setup_integration(hass)

    edition = hass.states.get(entity_id(hass, entry, "sensor", "edition"))
    assert edition.state == str(LAST_YEAR)
    assert edition.attributes["active"] is False
    assert edition.attributes["tracks"] == 10
    assert edition.attributes["starts_at"] == "2025-12-25T00:02:00+01:00"
    assert edition.attributes["ends_at"] == "2025-12-31T23:51:03+01:00"
    assert edition.attributes["excel_url"].endswith(".xls?v=1765830938")


async def test_position_sensor_shows_the_position_of_the_playing_track_in_the_chart(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    played = played_tracks_at(dt_util.utcnow())
    played["data"][0].update(artist="Queen", title="I Want It All")
    mock_nporadio2(aioclient_mock, played=played)

    entry = await setup_integration(hass)

    position = hass.states.get(entity_id(hass, entry, "sensor", "now_playing_position"))
    assert position.state == "1363"
    assert position.attributes["title"] == "I Want It All"
    assert position.attributes["previous_position"] == 1179
    assert position.attributes["change"] == -184
    assert position.attributes["movement"] == "fallen"
    player = hass.states.get(entity_id(hass, entry, "media_player", "now_playing"))
    assert player.attributes["top2000_position"] == 1363


async def test_nothing_plays_between_tracks(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    played = played_tracks_at(dt_util.utcnow(), newest_started_ago=timedelta(minutes=20))  # it ended 16 minutes ago
    mock_nporadio2(aioclient_mock, played=played)

    entry = await setup_integration(hass)

    player = hass.states.get(entity_id(hass, entry, "media_player", "now_playing"))
    assert player.state == "idle"
    assert player.attributes.get("media_title") is None
    position = hass.states.get(entity_id(hass, entry, "sensor", "now_playing_position"))
    assert position.state == STATE_UNKNOWN


async def test_what_is_playing_follows_the_radio(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)
    entry = await setup_integration(hass)
    player_id = entity_id(hass, entry, "media_player", "now_playing")
    assert hass.states.get(player_id).state == "playing"

    freezer.tick(timedelta(minutes=10))  # the track ended and the radio has not played another one
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get(player_id).state == "idle"


async def test_new_edition_is_picked_up_once_it_is_published(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))
    entry = await setup_integration(hass)
    edition_id = entity_id(hass, entry, "sensor", "edition")
    assert hass.states.get(edition_id).state == str(LAST_YEAR)

    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))
    freezer.tick(CHART_REFRESH_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get(edition_id).state == str(THIS_YEAR)


async def test_published_edition_is_not_swapped_for_an_older_one_when_a_refresh_fails(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))
    entry = await setup_integration(hass)
    chart = entry.runtime_data.chart
    assert chart.data.year == THIS_YEAR

    # The site now only answers for last year, for instance because it is broken for this year
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))
    freezer.tick(CHART_REFRESH_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert chart.last_update_success is False
    assert chart.data.year == THIS_YEAR


async def test_setup_is_tried_again_when_the_site_is_not_reachable(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, chart_exc=aiohttp.ClientConnectionError())

    entry = await setup_integration(hass)

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_is_tried_again_when_no_edition_is_published(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=())

    entry = await setup_integration(hass)

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_is_tried_again_when_the_played_tracks_are_not_available(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, played_status=503)

    entry = await setup_integration(hass)

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_is_tried_again_when_the_chart_is_not_a_chart(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=())
    aioclient_mock.get(f"https://www.nporadio2.nl/api/charts/npo-radio-2-top-2000-van-{THIS_YEAR}-12-25", json={"positions": []})

    entry = await setup_integration(hass)

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_entities_become_unavailable_when_the_played_tracks_cannot_be_fetched(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)
    entry = await setup_integration(hass)
    player_id = entity_id(hass, entry, "media_player", "now_playing")

    mock_nporadio2(aioclient_mock, played_status=503)
    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get(player_id).state == STATE_UNAVAILABLE


async def test_entry_is_unloaded(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)
    entry = await setup_integration(hass)
    player_id = entity_id(hass, entry, "media_player", "now_playing")

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.NOT_LOADED
    assert hass.states.get(player_id).state == STATE_UNAVAILABLE
