"""The tracks that were in the previous edition and are not in the edition on show."""

from dataclasses import replace
from datetime import timedelta

import aiohttp
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.top2000.chart import find_dropped_out, parse_edition
from custom_components.top2000.const import CHART_REFRESH_INTERVAL, DOMAIN, MOVEMENT_NEW, MOVEMENT_RISEN

from .common import (
    DROPPED_OUT_TRACKS,
    LAST_YEAR,
    SITE,
    chart_of,
    chart_url,
    entity_id,
    history_path_of,
    mock_nporadio2,
    previous_chart_of,
    setup_integration,
    statistics_page,
)

PREVIOUS_YEAR = LAST_YEAR - 1
DROPPED_POSITIONS = [position for position, *_ in DROPPED_OUT_TRACKS]


def editions():
    """The edition on show (the fixture, as the edition of LAST_YEAR) and the one before it."""
    return parse_edition(chart_of(LAST_YEAR)), parse_edition(previous_chart_of(PREVIOUS_YEAR))


def mock_with_previous_edition(aioclient_mock: AiohttpClientMocker) -> None:
    mock_nporadio2(
        aioclient_mock,
        published=(LAST_YEAR, PREVIOUS_YEAR),
        charts={PREVIOUS_YEAR: previous_chart_of(PREVIOUS_YEAR)},
    )


def dropped_out_state(hass: HomeAssistant, entry):
    return hass.states.get(entity_id(hass, entry, "sensor", "dropped_out"))


def test_the_tracks_that_no_track_names_as_its_previous_position_dropped_out():
    edition, previous = editions()

    dropped_out = find_dropped_out(previous, edition)

    assert dropped_out.year == PREVIOUS_YEAR
    assert [track.position for track in dropped_out.tracks] == DROPPED_POSITIONS


def test_a_track_that_dropped_out_keeps_how_it_did_in_the_previous_edition():
    edition, previous = editions()

    gone, new_the_year_before = find_dropped_out(previous, edition).tracks

    assert (gone.artist, gone.title) == ("Fleetwood Mac", "Dreams")
    assert (gone.previous_position, gone.change, gone.movement) == (9, 6, MOVEMENT_RISEN)
    assert gone.history_path == history_path_of("Fleetwood Mac", "Dreams")
    assert gone.broadcast_time is not None
    assert (new_the_year_before.previous_position, new_the_year_before.movement) == (None, MOVEMENT_NEW)


def test_nothing_dropped_out_when_every_position_is_named():
    edition, previous = editions()
    previous = replace(previous, tracks=tuple(track for track in previous.tracks if track.position not in DROPPED_POSITIONS))

    assert find_dropped_out(previous, edition).tracks == ()


async def test_the_sensor_counts_the_tracks_that_dropped_out(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_with_previous_edition(aioclient_mock)

    entry = await setup_integration(hass)
    state = dropped_out_state(hass, entry)

    assert state.state == "2"
    assert state.attributes["year"] == LAST_YEAR
    assert state.attributes["previous_year"] == PREVIOUS_YEAR
    assert [track["position"] for track in state.attributes["tracks"]] == DROPPED_POSITIONS
    assert state.attributes["tracks"][0] == {
        "position": 3,
        "previous_position": 9,
        "change": 6,
        "movement": "risen",
        "artist": "Fleetwood Mac",
        "title": "Dreams",
        "cover": state.attributes["tracks"][0]["cover"],
        "broadcast": state.attributes["tracks"][0]["broadcast"],
    }
    assert state.attributes["tracks"][1]["movement"] == "new"


async def test_the_sensor_does_not_know_what_dropped_out_without_the_previous_edition(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))  # the edition before it is not published

    entry = await setup_integration(hass)
    state = dropped_out_state(hass, entry)

    assert state.state == "unknown"
    assert state.attributes["year"] == LAST_YEAR
    assert "tracks" not in state.attributes


async def test_the_update_goes_on_when_the_previous_edition_cannot_be_loaded_and_tries_again_later(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(
        aioclient_mock,
        published=(LAST_YEAR,),
        charts={PREVIOUS_YEAR: aiohttp.ClientConnectionError("down")},
    )
    entry = await setup_integration(hass)
    assert hass.states.get(entity_id(hass, entry, "sensor", "edition")).state == str(LAST_YEAR)
    assert dropped_out_state(hass, entry).state == "unknown"

    mock_with_previous_edition(aioclient_mock)  # it is back
    freezer.tick(CHART_REFRESH_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert dropped_out_state(hass, entry).state == "2"


async def test_the_previous_edition_is_fetched_once(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_with_previous_edition(aioclient_mock)
    await setup_integration(hass)

    freezer.tick(CHART_REFRESH_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    fetched = [call for call in aioclient_mock.mock_calls if str(call[1]) == chart_url(PREVIOUS_YEAR)]
    assert len(fetched) == 1


async def test_the_card_gets_the_tracks_that_dropped_out_with_the_chart(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_with_previous_edition(aioclient_mock)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await client.receive_json()  # the result
    dropped_out = (await client.receive_json())["event"]["edition"]["dropped_out"]

    assert dropped_out["year"] == PREVIOUS_YEAR
    assert [track["position"] for track in dropped_out["tracks"]] == DROPPED_POSITIONS
    assert dropped_out["tracks"][0]["previous"] == 9
    assert dropped_out["tracks"][0]["movement"] == "risen"
    assert dropped_out["tracks"][0]["title"] == "Dreams"


async def test_the_card_gets_no_tracks_that_dropped_out_without_the_previous_edition(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await client.receive_json()
    chart = (await client.receive_json())["event"]

    assert chart["edition"]["dropped_out"] is None


async def test_track_history_of_a_track_that_dropped_out_ends_with_the_edition_it_is_not_in(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_with_previous_edition(aioclient_mock)
    aioclient_mock.get(SITE + history_path_of("Fleetwood Mac", "Dreams"), text=statistics_page(77))
    aioclient_mock.get(
        f"{SITE}/api/statistics/positions/track/77",
        json=[
            {"name": str(PREVIOUS_YEAR - 1), "position": 12, "release_year": 1977},
            {"name": str(PREVIOUS_YEAR), "position": 3, "release_year": 1977},
        ],  # the statistics do not have the edition on show yet
    )
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 3, "dropped_out": True})
    response = await client.receive_json()

    assert response["success"]
    history = response["result"]
    assert history["release_year"] == 1977
    assert history["years"] == [
        {"year": PREVIOUS_YEAR - 1, "position": 12},
        {"year": PREVIOUS_YEAR, "position": 3},
        {"year": LAST_YEAR, "position": None},
    ]
    assert history["summary"]["editions"] == 3
    assert history["summary"]["appearances"] == 2
    assert history["summary"]["best"] == {"year": PREVIOUS_YEAR, "position": 3}


async def test_track_history_of_a_position_that_did_not_drop_out_is_an_error(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_with_previous_edition(aioclient_mock)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 1, "dropped_out": True})
    response = await client.receive_json()

    assert not response["success"]
    assert response["error"]["code"] == "not_found"


async def test_track_history_of_a_track_that_dropped_out_is_an_error_without_the_previous_edition(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 3, "dropped_out": True})
    response = await client.receive_json()

    assert not response["success"]
    assert response["error"]["code"] == "not_found"
