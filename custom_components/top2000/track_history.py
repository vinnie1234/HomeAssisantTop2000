from __future__ import annotations

from .api import Top2000Api
from .history import parse_history, parse_track_id
from .models import TrackHistory


class TrackHistoryService:
    """Looks up how a track did in the editions, and remembers the answer.

    The statistics gain a year when an edition is published, so the edition on show is part of the key
    of what is remembered: a new edition starts with an empty memory. At most 2000 tracks per edition.
    """

    def __init__(self, api: Top2000Api) -> None:
        self._api = api
        self._remembered: dict[tuple[int, str], TrackHistory] = {}

    async def async_get(self, history_path: str, *, edition_year: int) -> TrackHistory:
        key = (edition_year, history_path)
        history = self._remembered.get(key)
        if history is None:
            history = await self._async_fetch(history_path)
            self._remembered[key] = history
        return history

    async def _async_fetch(self, history_path: str) -> TrackHistory:
        page = await self._api.async_get_statistics_page(history_path)
        track_id = parse_track_id(page)
        raw = await self._api.async_get_statistics_positions(track_id)
        return parse_history(track_id, raw)
