from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import Top2000Api
from .chart import find_dropped_out, parse_edition
from .const import (
    CHART_REFRESH_INTERVAL,
    CHART_RETRY_INTERVAL,
    CONF_EDITION,
    CONF_SCAN_INTERVAL,
    DEFAULT_EDITION,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    EDITION_LAST_YEAR,
    EDITIONS_TO_TRY,
)
from .errors import Top2000ApiError, Top2000Error
from .matching import TrackMatcher
from .models import DroppedOut, Edition, NowPlaying
from .now_playing import parse_now_playing

_LOGGER = logging.getLogger(__name__)


class Top2000ChartCoordinator(DataUpdateCoordinator[Edition]):
    """The Top 2000 of this year or of last year, as chosen. A new edition is picked up by itself once it is published."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: Top2000Api) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} chart",
            config_entry=entry,
            update_interval=CHART_REFRESH_INTERVAL,
        )
        self._api = api
        self._edition_choice = entry.options.get(CONF_EDITION, DEFAULT_EDITION)
        # Finds the chart entry of a played track; replaced together with the edition
        self.matcher = TrackMatcher(())
        # The tracks that were in the previous edition and are not in this one; replaced together with the edition.
        # None: the previous edition is not available, so it is not known what dropped out.
        self.dropped_out: DroppedOut | None = None
        # The previous edition does not change any more, so it is fetched once
        self._previous_edition: Edition | None = None

    async def _async_update_data(self) -> Edition:
        try:
            edition = await self._async_fetch_newest_edition()
        except Top2000Error as err:
            raise UpdateFailed(str(err), retry_after=CHART_RETRY_INTERVAL.total_seconds()) from err
        self.matcher = TrackMatcher(edition.tracks)
        self.dropped_out = await self._async_find_dropped_out(edition)
        return edition

    async def _async_find_dropped_out(self, edition: Edition) -> DroppedOut | None:
        """What dropped out of the previous edition. It is a nice to have: when the previous edition cannot be loaded,
        the update goes on without it and the next update tries again."""
        previous = await self._async_previous_edition(edition.year - 1)
        return find_dropped_out(previous, edition) if previous else None

    async def _async_previous_edition(self, year: int) -> Edition | None:
        if self._previous_edition and self._previous_edition.year == year:
            return self._previous_edition
        try:
            raw = await self._api.async_get_chart(year)
            self._previous_edition = parse_edition(raw) if raw is not None else None
        except Top2000Error as err:
            _LOGGER.warning("Could not load the Top 2000 of %s, so what dropped out of it is not known: %s", year, err)
            self._previous_edition = None
        return self._previous_edition

    async def _async_fetch_newest_edition(self) -> Edition:
        for year in self._candidate_years():
            raw = await self._api.async_get_chart(year)
            if raw is not None:
                return parse_edition(raw)
        raise Top2000ApiError("No edition of the Top 2000 is published")

    def _candidate_years(self) -> range:
        """The wanted year first (this year, or last year), then back. Never further back than the edition we
        already have: a failing request must not swap a newer edition for an older one."""
        this_year = dt_util.now().year
        newest = this_year - 1 if self._edition_choice == EDITION_LAST_YEAR else this_year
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
