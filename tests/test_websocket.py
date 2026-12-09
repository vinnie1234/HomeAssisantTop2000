from datetime import datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.top2000.const import DOMAIN

from .common import (
    DEFAULT_SECONDS_PLAYED,
    FIRST_TRACK_PAGE_URL,
    FIRST_TRACK_POSITIONS_URL,
    LAST_YEAR,
    THIS_YEAR,
    mock_nporadio2,
    setup_integration,
)


async def test_subscription_sends_the_chart_and_what_is_playing(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    result = await client.receive_json()
    chart = (await client.receive_json())["event"]
    votes = (await client.receive_json())["event"]
    now_playing = (await client.receive_json())["event"]

    assert result["success"]
    assert votes == {"kind": "votes", "votes": {}}
    assert chart["kind"] == "chart"
    assert chart["edition"]["year"] == LAST_YEAR
    assert chart["edition"]["active"] is False
    assert [track["position"] for track in chart["edition"]["tracks"]] == [1, 2, 348, 1098, 1334, 1363, 1459, 1697, 1829, 2000]
    first = chart["edition"]["tracks"][0]
    assert first == {
        "position": 1,
        "previous": 1,
        "change": 0,
        "movement": "stale",
        "artist": "Queen",
        "title": "Bohemian Rhapsody",
        "cover": first["cover"],
        "broadcast": "2025-12-31T23:51:03+01:00",
    }
    new_entry = next(track for track in chart["edition"]["tracks"] if track["position"] == 1829)
    assert (new_entry["previous"], new_entry["change"], new_entry["movement"]) == (None, None, "new")

    assert now_playing["kind"] == "now_playing"
    assert now_playing["current"]["title"] == "History Repeating"
    assert datetime.fromisoformat(now_playing["current"]["started"]) == dt_util.utcnow() - timedelta(seconds=DEFAULT_SECONDS_PLAYED)
    assert now_playing["current"]["position"] is None
    assert [played["title"] for played in now_playing["recent"]][:3] == ["History Repeating", "Pure Shores", "I Want It All"]
    assert now_playing["recent"][2]["position"] == 1363


async def test_subscription_gets_what_is_playing_again_after_every_refresh(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    for _ in range(4):  # the result, the chart, the votes and what is playing
        await client.receive_json()

    freezer.tick(timedelta(minutes=10))  # the track ended
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    update = (await client.receive_json())["event"]

    assert update["kind"] == "now_playing"  # the chart is not sent again, it did not change
    assert update["current"] is None


async def test_track_history_has_the_position_in_every_edition(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 1})
    response = await client.receive_json()

    assert response["success"]
    history = response["result"]
    assert history["release_year"] == 1975
    assert len(history["years"]) == 27
    assert history["years"][0] == {"year": 1999, "position": 1}
    assert history["summary"] == {
        "editions": 27,
        "appearances": 27,
        "best": {"year": 1999, "position": 1},
        "worst": {"year": 2005, "position": 2},
        "average_position": 1,
        "first_year": 1999,
    }


async def test_track_history_is_remembered(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    for _ in range(2):
        await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 1})
        assert (await client.receive_json())["success"]

    requested = [str(call[1]) for call in aioclient_mock.mock_calls]
    assert requested.count(FIRST_TRACK_PAGE_URL) == 1
    assert requested.count(FIRST_TRACK_POSITIONS_URL) == 1


async def test_track_history_has_the_edition_on_show_when_the_statistics_do_not_have_it_yet(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock, published=(THIS_YEAR,))  # the statistics of the track end in 2025
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 1})
    response = await client.receive_json()

    assert response["success"]
    assert len(response["result"]["years"]) == 28
    assert response["result"]["years"][-1] == {"year": THIS_YEAR, "position": 1}
    assert response["result"]["summary"]["editions"] == 28


async def test_track_history_of_a_position_that_does_not_exist_is_an_error(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 3})
    response = await client.receive_json()

    assert not response["success"]
    assert response["error"]["code"] == "not_found"


async def test_track_history_that_cannot_be_fetched_is_an_error(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    await setup_integration(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(FIRST_TRACK_PAGE_URL, status=500)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 1})
    response = await client.receive_json()

    assert not response["success"]
    assert response["error"]["code"] == "history_unavailable"


async def test_track_history_needs_a_position_of_at_least_one(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": f"{DOMAIN}/track_history", "position": 0})
    response = await client.receive_json()

    assert not response["success"]
    assert response["error"]["code"] == "invalid_format"
