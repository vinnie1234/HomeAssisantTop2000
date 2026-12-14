"""Votes inside Home Assistant: the websocket commands, the storage, and the entities that say who voted."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.top2000.const import CHART_REFRESH_INTERVAL, DOMAIN, VOTES_STORAGE_KEY

from .common import (
    LAST_YEAR,
    THIS_YEAR,
    entity_id,
    fixture_history_path,
    mock_nporadio2,
    played_tracks_at,
    setup_integration,
)

VINCENT = "person.vincent"
ANNA = "person.anna"
I_WANT_IT_ALL = 1363  # in the fixture chart


def add_persons(hass: HomeAssistant) -> None:
    hass.states.async_set(VINCENT, "home", {"friendly_name": "Vincent"})
    hass.states.async_set(ANNA, "not_home", {"friendly_name": "Anna"})


def stored_votes(hass_storage: dict) -> dict:
    return hass_storage[VOTES_STORAGE_KEY]["data"]["votes"]


async def subscribe(client) -> list[dict]:
    """Subscribe and read what comes first: the result, the chart, the votes and what is playing."""
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    return [await client.receive_json() for _ in range(4)]


async def events_until(client, kind: str) -> list[dict]:
    """The events up to and including the first one of this kind."""
    events = []
    for _ in range(10):
        event = (await client.receive_json())["event"]
        events.append(event)
        if event["kind"] == kind:
            return events
    raise AssertionError(f"no {kind} event in {[event['kind'] for event in events]}")


async def vote(client, command: str, person: str, position: int) -> dict:
    """Send a vote command; returns its answer, whatever event comes before it."""
    await client.send_json_auto_id({"type": f"{DOMAIN}/{command}", "person": person, "position": position})
    message = await client.receive_json()
    while message["type"] == "event":
        message = await client.receive_json()
    return message


async def test_a_vote_is_sent_to_the_card_and_stored(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    await subscribe(client)

    await client.send_json_auto_id({"type": f"{DOMAIN}/add_vote", "person": VINCENT, "position": 348})
    event = await client.receive_json()
    answer = await client.receive_json()

    assert event["event"] == {"kind": "votes", "votes": {VINCENT: [348]}}
    assert answer["success"]
    assert stored_votes(hass_storage) == {str(LAST_YEAR): {VINCENT: [fixture_history_path(348)]}}


async def test_votes_of_several_persons_are_kept_apart(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)

    for person, position in ((VINCENT, 1363), (ANNA, 1), (VINCENT, 1)):
        assert (await vote(client, "add_vote", person, position))["success"]

    assert entry.runtime_data.votes.positions() == {VINCENT: (1, 1363), ANNA: (1,)}


async def test_a_vote_is_removed(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    await subscribe(client)
    assert (await vote(client, "add_vote", VINCENT, 348))["success"]

    await client.send_json_auto_id({"type": f"{DOMAIN}/remove_vote", "person": VINCENT, "position": 348})
    event = await client.receive_json()
    answer = await client.receive_json()

    assert event["event"] == {"kind": "votes", "votes": {}}
    assert answer["success"]
    assert stored_votes(hass_storage) == {}


async def test_the_same_vote_twice_is_one_vote(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    entry = await setup_integration(hass)
    heard = []
    entry.runtime_data.votes.async_add_listener(lambda: heard.append(True))
    client = await hass_ws_client(hass)

    for _ in range(2):
        assert (await vote(client, "add_vote", VINCENT, 348))["success"]

    assert entry.runtime_data.votes.positions() == {VINCENT: (348,)}
    assert len(heard) == 1  # the second one was not a change


async def test_only_a_track_that_is_in_the_chart_gets_a_vote(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)

    answer = await vote(client, "add_vote", VINCENT, 3)  # the fixture chart has no position 3

    assert not answer["success"]
    assert answer["error"]["code"] == "not_found"
    assert entry.runtime_data.votes.positions() == {}
    assert VOTES_STORAGE_KEY not in hass_storage


async def test_a_vote_needs_a_person_of_home_assistant(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    hass.states.async_set("sensor.vincent", "5")
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)

    for who in ("person.nobody", "sensor.vincent", "vincent"):
        answer = await vote(client, "add_vote", who, 1)
        assert answer["error"]["code"] == "unknown_person", who

    assert entry.runtime_data.votes.positions() == {}


async def test_a_vote_for_a_person_that_is_gone_can_still_be_removed(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)
    assert (await vote(client, "add_vote", ANNA, 1))["success"]

    hass.states.async_remove(ANNA)
    assert (await vote(client, "remove_vote", ANNA, 1))["success"]

    assert entry.runtime_data.votes.positions() == {}


async def test_a_vote_needs_a_position_of_at_least_one(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    answer = await vote(client, "add_vote", VINCENT, 0)

    assert answer["error"]["code"] == "invalid_format"


async def test_votes_are_still_there_after_a_reload(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)
    assert (await vote(client, "add_vote", VINCENT, 1363))["success"]

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.votes.positions() == {VINCENT: (1363,)}


async def test_the_card_gets_the_votes_again_when_the_integration_is_reloaded(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)
    assert (await vote(client, "add_vote", VINCENT, 1363))["success"]
    await subscribe(client)

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    votes = (await events_until(client, "votes"))[-1]

    assert votes == {"kind": "votes", "votes": {VINCENT: [1363]}}


async def test_votes_of_another_edition_are_not_shown(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict,
) -> None:
    hass_storage[VOTES_STORAGE_KEY] = {
        "version": 1,
        "key": VOTES_STORAGE_KEY,
        "data": {"votes": {str(LAST_YEAR - 1): {VINCENT: [fixture_history_path(1)]}}},
    }
    mock_nporadio2(aioclient_mock)
    entry = await setup_integration(hass)

    assert entry.runtime_data.votes.positions() == {}


async def test_votes_are_for_the_edition_on_show_and_a_new_edition_starts_without_votes(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict,
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))
    add_persons(hass)
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)
    assert (await vote(client, "add_vote", VINCENT, 1))["success"]
    await subscribe(client)

    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))
    freezer.tick(CHART_REFRESH_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await events_until(client, "chart")
    votes_after_chart = (await client.receive_json())["event"]

    assert entry.runtime_data.chart.data.year == THIS_YEAR
    assert votes_after_chart == {"kind": "votes", "votes": {}}
    assert stored_votes(hass_storage) == {str(LAST_YEAR): {VINCENT: [fixture_history_path(1)]}}  # last year's vote is kept


async def test_stored_votes_that_cannot_be_read_do_not_stop_the_integration(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_storage: dict,
    caplog,
) -> None:
    hass_storage[VOTES_STORAGE_KEY] = {"version": 1, "key": VOTES_STORAGE_KEY, "data": {"votes": "garbage"}}
    mock_nporadio2(aioclient_mock)

    entry = await setup_integration(hass)

    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.votes.positions() == {}
    assert "Cannot read the stored votes" in caplog.text


async def test_the_votes_go_when_the_integration_is_removed(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
    hass_storage: dict,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)
    assert (await vote(client, "add_vote", VINCENT, 1))["success"]
    assert VOTES_STORAGE_KEY in hass_storage

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert VOTES_STORAGE_KEY not in hass_storage


async def test_entities_say_who_voted_for_the_track_that_is_playing(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    played = played_tracks_at(dt_util.utcnow())
    played["data"][0].update(artist="Queen", title="I Want It All")
    mock_nporadio2(aioclient_mock, played=played)
    add_persons(hass)
    entry = await setup_integration(hass)
    player_id = entity_id(hass, entry, "media_player", "now_playing")
    position_id = entity_id(hass, entry, "sensor", "now_playing_position")
    assert hass.states.get(player_id).attributes["voted_by"] == []
    assert hass.states.get(position_id).attributes["voted_by"] == []
    client = await hass_ws_client(hass)

    for person in (VINCENT, ANNA):
        assert (await vote(client, "add_vote", person, I_WANT_IT_ALL))["success"]
    await hass.async_block_till_done()  # the entities write their new state, without waiting for a refresh

    assert hass.states.get(player_id).attributes["voted_by"] == [ANNA, VINCENT]
    assert hass.states.get(position_id).attributes["voted_by"] == [ANNA, VINCENT]

    assert (await vote(client, "remove_vote", ANNA, I_WANT_IT_ALL))["success"]
    await hass.async_block_till_done()

    assert hass.states.get(player_id).attributes["voted_by"] == [VINCENT]


async def test_the_lists_of_tracks_of_the_sensors_are_kept_out_of_the_database(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)
    entry = await setup_integration(hass)

    def unrecorded(key: str) -> frozenset[str]:
        return hass.states.get(entity_id(hass, entry, "sensor", key)).state_info["unrecorded_attributes"]

    assert "persons" in unrecorded("votes")
    assert "tracks" in unrecorded("dropped_out")


async def test_votes_sensor_lists_the_tracks_of_each_person_in_the_order_they_are_on_the_radio(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    mock_nporadio2(aioclient_mock)
    add_persons(hass)
    entry = await setup_integration(hass)
    sensor_id = entity_id(hass, entry, "sensor", "votes")
    assert hass.states.get(sensor_id).state == "0"
    assert hass.states.get(sensor_id).attributes["persons"] == {}
    client = await hass_ws_client(hass)

    for person, position in ((VINCENT, 1), (VINCENT, I_WANT_IT_ALL), (ANNA, 348)):
        assert (await vote(client, "add_vote", person, position))["success"]
    await hass.async_block_till_done()

    votes = hass.states.get(sensor_id)
    assert votes.state == "3"
    assert votes.attributes["year"] == LAST_YEAR
    assert votes.attributes["persons"] == {
        VINCENT: [  # number 1 is on the radio last, so it comes after the track at 1363
            {
                "position": I_WANT_IT_ALL,
                "artist": "Queen",
                "title": "I Want It All",
                "broadcast": "2025-12-27T01:35:45+01:00",
            },
            {
                "position": 1,
                "artist": "Queen",
                "title": "Bohemian Rhapsody",
                "broadcast": "2025-12-31T23:51:03+01:00",
            },
        ],
        ANNA: [
            {"position": 348, "artist": "The Scene", "title": "Blauw", "broadcast": "2025-12-30T14:46:58+01:00"}
        ],
    }

    assert (await vote(client, "remove_vote", VINCENT, 1))["success"]
    await hass.async_block_till_done()

    assert hass.states.get(sensor_id).state == "2"
    assert [track["position"] for track in hass.states.get(sensor_id).attributes["persons"][VINCENT]] == [I_WANT_IT_ALL]


async def test_a_vote_for_another_track_does_not_show_on_the_entities(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    hass_ws_client: WebSocketGenerator,
) -> None:
    played = played_tracks_at(dt_util.utcnow())
    played["data"][0].update(artist="Queen", title="I Want It All")
    mock_nporadio2(aioclient_mock, played=played)
    add_persons(hass)
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)

    assert (await vote(client, "add_vote", VINCENT, 1))["success"]  # Bohemian Rhapsody, not the track that plays
    await hass.async_block_till_done()

    assert hass.states.get(entity_id(hass, entry, "media_player", "now_playing")).attributes["voted_by"] == []
