from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import Top2000Api
from .chart import parse_edition
from .const import (
    CHART_REFRESH_INTERVAL,
    CHART_RETRY_INTERVAL,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    EDITIONS_TO_TRY,
)
from .errors import Top2000ApiError, Top2000Error
from .matching import TrackMatcher
from .models import Edition, NowPlaying
from .now_playing import parse_now_playing

_LOGGER = logging.getLogger(__name__)


class Top2000ChartCoordinator(DataUpdateCoordinator[Edition]):
    """The newest published Top 2000. A new edition is picked up by itself once it is published."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: Top2000Api) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} chart",
            config_entry=entry,
            update_interval=CHART_REFRESH_INTERVAL,
        )
        self._api = api
        # Finds the chart entry of a played track; replaced together with the edition
        self.matcher = TrackMatcher(())

    async def _async_update_data(self) -> Edition:
        try:
            edition = await self._async_fetch_newest_edition()
        except Top2000Error as err:
            raise UpdateFailed(str(err), retry_after=CHART_RETRY_INTERVAL.total_seconds()) from err
        self.matcher = TrackMatcher(edition.tracks)
        return edition

    async def _async_fetch_newest_edition(self) -> Edition:
        for year in self._candidate_years():
            raw = await self._api.async_get_chart(year)
            if raw is not None:
                return parse_edition(raw)
        raise Top2000ApiError("No edition of the Top 2000 is published")

    def _candidate_years(self) -> range:
        """This year first, then back. Never further back than the edition we already have:
        a failing request must not swap a newer edition for an older one."""
        newest = dt_util.now().year
        oldest = min(self.data.year, newest) if self.data else newest - EDITIONS_TO_TRY + 1
        return range(newest, oldest - 1, -1)


class Top2000NowPlayingCoordinator(DataUpdateCoordinator[NowPlaying]):
    """What Radio 2 plays now and played lately, with the position of each track in the Top 2000."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: Top2000Api,
        chart: Top2000ChartCoordinator,
    ) -> None:
        interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} now playing",
            config_entry=entry,
            update_interval=timedelta(seconds=interval),
        )
        self._api = api
        self._chart = chart

    async def _async_update_data(self) -> NowPlaying:
        try:
            raw = await self._api.async_get_played_tracks()
            return parse_now_playing(raw, dt_util.utcnow(), self._chart.matcher)
        except Top2000Error as err:
            raise UpdateFailed(str(err)) from err
