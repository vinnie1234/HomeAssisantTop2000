"""The HTTP calls to nporadio2.nl. Returns what the site answers; reading it is done in chart.py, now_playing.py and history.py."""

from __future__ import annotations

import json
from typing import Any

import aiohttp

from .const import BASE_URL, CHART_URL, PLAYED_TRACKS_URL, STATISTICS_POSITIONS_URL
from .errors import Top2000ApiError, Top2000DataError, Top2000HttpError

HEADERS = {
    "accept": "application/json, text/html",
    "user-agent": "HomeAssistant-Top2000 (+https://github.com/vinnie1234/HomeAssisantTop2000)",
}
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)


class Top2000Api:
    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def async_get_chart(self, year: int) -> dict | None:
        """The chart of an edition, None when that edition is not published (yet)."""
        try:
            return await self._get_json(CHART_URL.format(year=year))
        except Top2000HttpError:
            return None

    async def async_get_played_tracks(self) -> dict:
        return await self._get_json(PLAYED_TRACKS_URL)

    async def async_get_statistics_page(self, history_path: str) -> str:
        """The statistics page of a track; `history_path` is what the chart gives as the history URL."""
        body = await self._get(BASE_URL + history_path)
        return body.decode("utf-8", errors="replace")

    async def async_get_statistics_positions(self, track_id: int) -> list[dict]:
        return await self._get_json(STATISTICS_POSITIONS_URL.format(track_id=track_id))

    async def _get_json(self, url: str) -> Any:
        body = await self._get(url)
        try:
            return json.loads(body)
        except ValueError as err:
            raise Top2000DataError(f"{url} did not answer with JSON") from err

    async def _get(self, url: str) -> bytes:
        try:
            async with self._session.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT) as response:
                response.raise_for_status()
                return await response.read()
        except aiohttp.ClientResponseError as err:
            raise Top2000HttpError(err.status, url) from err
        except (aiohttp.ClientError, TimeoutError) as err:
            raise Top2000ApiError(f"Could not reach {url}: {err}") from err
