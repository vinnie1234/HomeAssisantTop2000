"""The votes of this installation, kept in the storage of Home Assistant.

Changing the options reloads the integration, so the votes are not options: they have their own storage, and
whoever shows them (the card, the entities) listens to the book.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import PERSON_PREFIX, VOTES_STORAGE_KEY, VOTES_STORAGE_VERSION
from .coordinator import Top2000ChartCoordinator
from .errors import Top2000DataError, Top2000VoteError
from .models import Track
from .votes import (
    Votes,
    add_vote,
    positions_by_person,
    remove_vote,
    voted_tracks_by_person,
    voters_of,
    votes_from_storage,
    votes_to_storage,
)

_LOGGER = logging.getLogger(__name__)


def _store(hass: HomeAssistant) -> Store[dict]:
    return Store(hass, VOTES_STORAGE_VERSION, VOTES_STORAGE_KEY)


async def async_remove_stored_votes(hass: HomeAssistant) -> None:
    """Forget the votes, when the integration is removed."""
    await _store(hass).async_remove()


class VoteBook:
    """The votes for the tracks of the edition on show. Only tracks that are in that edition can get a vote."""

    def __init__(self, hass: HomeAssistant, chart: Top2000ChartCoordinator) -> None:
        self._hass = hass
        self._chart = chart
        self._store = _store(hass)
        self._votes = Votes()
        self._lock = asyncio.Lock()  # one change at a time: each starts from the votes the one before it left
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        if stored is None:
            return
        try:
            self._votes = votes_from_storage(stored)
        except Top2000DataError as err:
            # The votes are not worth an integration that does not start; the next vote replaces the stored ones
            _LOGGER.error("Cannot read the stored votes, starting without votes: %s", err)

    def positions(self) -> dict[str, tuple[int, ...]]:
        """The positions in the edition on show of the tracks each person voted for."""
        edition = self._chart.data
        return positions_by_person(self._votes, edition) if edition else {}

    def tracks(self) -> dict[str, tuple[Track, ...]]:
        """The tracks of the edition on show each person voted for, best position first."""
        edition = self._chart.data
        return voted_tracks_by_person(self._votes, edition) if edition else {}

    def voters_of(self, track: Track) -> tuple[str, ...]:
        """The persons who voted for this track of the edition on show."""
        edition = self._chart.data
        return voters_of(self._votes, edition.year, track.history_path) if edition else ()

    async def async_add(self, person: str, position: int) -> None:
        """Add a vote of a person for the track at this position. Does nothing when it is there already."""
        if not person.startswith(PERSON_PREFIX) or self._hass.states.get(person) is None:
            raise Top2000VoteError("unknown_person", f"{person} is not a person of Home Assistant")
        await self._async_change(person, position, add_vote)

    async def async_remove(self, person: str, position: int) -> None:
        """Remove the vote of a person for the track at this position. Does nothing when there is none."""
        await self._async_change(person, position, remove_vote)

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call `listener` after every change; returns what stops it."""
        self._listeners.append(listener)

        @callback
        def _remove() -> None:
            self._listeners.remove(listener)

        return _remove

    async def _async_change(self, person: str, position: int, change: Callable[..., Votes]) -> None:
        edition = self._chart.data
        if edition is None:
            raise Top2000VoteError("not_ready", "The Top 2000 is not loaded yet")
        track = next((track for track in edition.tracks if track.position == position), None)
        if track is None:
            raise Top2000VoteError("not_found", f"There is no position {position} in the Top 2000 of {edition.year}")

        async with self._lock:
            updated = change(self._votes, edition.year, person, track.history_path)
            if updated is self._votes:
                return
            await self._store.async_save(votes_to_storage(updated))  # kept only when it is saved
            self._votes = updated
        for listener in list(self._listeners):
            listener()
