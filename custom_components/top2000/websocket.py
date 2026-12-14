"""Websocket feed for the Top 2000 card.

The chart has 2000 tracks, so it is only sent when the chart changes; what is playing is sent on its own, every
time it is fetched, and so are the votes, whenever one is added or removed. The statistics of a track are fetched
when the card asks for them.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SIGNAL_READY
from .errors import Top2000Error, Top2000VoteError
from .history import summarize, with_edition
from .payload import edition_payload, history_payload, now_playing_payload, votes_payload
from .runtime import Top2000Runtime
from .vote_book import VoteBook

KIND_CHART = "chart"
KIND_NOW_PLAYING = "now_playing"
KIND_VOTES = "votes"


def _loaded_runtime(hass: HomeAssistant) -> Top2000Runtime | None:
    # SETUP_IN_PROGRESS: SIGNAL_READY is sent before Home Assistant marks the entry LOADED
    active = (ConfigEntryState.LOADED, ConfigEntryState.SETUP_IN_PROGRESS)
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state in active:
            return getattr(entry, "runtime_data", None)
    return None


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_track_history)
    websocket_api.async_register_command(hass, ws_add_vote)
    websocket_api.async_register_command(hass, ws_remove_vote)


def _send_on_update(
    connection: websocket_api.ActiveConnection, msg_id: int, runtime: Top2000Runtime
) -> Callable[[], None]:
    """Send the chart, what is playing and the votes now and after every update; returns what stops it."""

    @callback
    def _send_votes() -> None:
        payload = {"kind": KIND_VOTES, **votes_payload(runtime.votes.positions())}
        connection.send_message(websocket_api.event_message(msg_id, payload))

    @callback
    def _send_chart() -> None:
        payload = {"kind": KIND_CHART, **edition_payload(runtime.chart.data, runtime.chart.dropped_out)}
        connection.send_message(websocket_api.event_message(msg_id, payload))
        _send_votes()  # the positions of the votes are the ones of this edition

    @callback
    def _send_now_playing() -> None:
        payload = {"kind": KIND_NOW_PLAYING, **now_playing_payload(runtime.now_playing.data)}
        connection.send_message(websocket_api.event_message(msg_id, payload))

    stop_chart = runtime.chart.async_add_listener(_send_chart)
    stop_now_playing = runtime.now_playing.async_add_listener(_send_now_playing)
    stop_votes = runtime.votes.async_add_listener(_send_votes)
    _send_chart()
    _send_now_playing()

    @callback
    def _stop() -> None:
        stop_chart()
        stop_now_playing()
        stop_votes()

    return _stop


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    stop_sending: Callable[[], None] | None = None

    @callback
    def _attach() -> None:
        # Also runs when the integration is reloaded (options changed): the old
        # runtime is gone, so move this subscription to the new one.
        nonlocal stop_sending
        if stop_sending:
            stop_sending()
            stop_sending = None
        runtime = _loaded_runtime(hass)
        if runtime is not None:
            stop_sending = _send_on_update(connection, msg["id"], runtime)

    unsubscribe_signal = async_dispatcher_connect(hass, SIGNAL_READY, _attach)

    @callback
    def _unsubscribe() -> None:
        unsubscribe_signal()
        if stop_sending:
            stop_sending()

    connection.subscriptions[msg["id"]] = _unsubscribe
    connection.send_result(msg["id"])
    _attach()


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/track_history",
        vol.Required("position"): vol.All(int, vol.Range(min=1)),
        # The position is one of the tracks that dropped out (their position in the previous edition), not of the edition on show
        vol.Optional("dropped_out", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_track_history(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """How the track at this position of the edition on show (or of the previous edition, for a track that dropped out)
    did in the editions."""
    runtime = _loaded_runtime(hass)
    edition = runtime.chart.data if runtime else None
    if edition is None:
        connection.send_error(msg["id"], "not_ready", "The Top 2000 is not loaded yet")
        return
    dropped_out = runtime.chart.dropped_out
    tracks = (dropped_out.tracks if dropped_out else ()) if msg["dropped_out"] else edition.tracks
    track = next((track for track in tracks if track.position == msg["position"]), None)
    if track is None:
        connection.send_error(msg["id"], "not_found", f"There is no position {msg['position']} in the Top 2000")
        return

    try:
        remembered = await runtime.history.async_get(track.history_path, edition_year=edition.year)
    except Top2000Error as err:
        connection.send_error(msg["id"], "history_unavailable", str(err))
        return
    if msg["dropped_out"]:
        # It was in the previous edition and is not in this one
        history = with_edition(with_edition(remembered, dropped_out.year, track.position), edition.year, None)
    else:
        history = with_edition(remembered, edition.year, track.position)
    connection.send_result(msg["id"], history_payload(history, summarize(history)))


_VOTE_SCHEMA = {vol.Required("person"): str, vol.Required("position"): vol.All(int, vol.Range(min=1))}


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/add_vote", **_VOTE_SCHEMA})
@websocket_api.async_response
async def ws_add_vote(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """A person voted for the track at this position of the edition on show."""
    await _async_change_vote(hass, connection, msg, VoteBook.async_add)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/remove_vote", **_VOTE_SCHEMA})
@websocket_api.async_response
async def ws_remove_vote(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """A person did not vote for the track at this position after all."""
    await _async_change_vote(hass, connection, msg, VoteBook.async_remove)


async def _async_change_vote(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict,
    change: Callable[[VoteBook, str, int], Awaitable[None]],
) -> None:
    runtime = _loaded_runtime(hass)
    if runtime is None:
        connection.send_error(msg["id"], "not_ready", "The Top 2000 is not loaded yet")
        return
    try:
        await change(runtime.votes, msg["person"], msg["position"])
    except Top2000VoteError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    connection.send_result(msg["id"])  # the card hears the new votes from its subscription
