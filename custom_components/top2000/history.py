"""Reads the statistics of nporadio2.nl: how a track did in the editions."""

from __future__ import annotations

import json
import re

from .errors import Top2000DataError
from .models import HistorySummary, TrackHistory, YearPosition

_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)


def parse_track_id(statistics_page: str) -> int:
    """The id of the track in the statistics, read from the statistics page of the track.

    The chart and the statistics do not share ids, and the slugs of the two differ now and then
    ("rooster-albumversie" against "rooster"), but the page that the chart links to knows its track.
    """
    match = _NEXT_DATA.search(statistics_page)
    if match is None:
        raise Top2000DataError("The statistics page has no track data")
    try:
        return int(json.loads(match.group(1))["props"]["pageProps"]["initialTrack"]["id"])
    except (KeyError, TypeError, ValueError) as err:
        raise Top2000DataError(f"Unexpected format of the statistics page: {err!r}") from err


def parse_history(track_id: int, raw: list[dict]) -> TrackHistory:
    """Turn the answer of the positions API into a TrackHistory."""
    try:
        years = tuple(sorted((YearPosition(int(row["name"]), row.get("position")) for row in raw), key=lambda y: y.year))
        release_year = next((row["release_year"] for row in raw if row.get("release_year")), None)
    except (KeyError, TypeError, ValueError) as err:
        raise Top2000DataError(f"Unexpected format of the track statistics: {err!r}") from err
    return TrackHistory(track_id=track_id, release_year=release_year, years=years)


def with_edition(history: TrackHistory, year: int, position: int | None) -> TrackHistory:
    """The history with the position of an edition (None: the track is not in it). The chart is the authority on
    its own edition, and the statistics may not have that year yet (or not have the track in it yet)."""
    other_years = (entry for entry in history.years if entry.year != year)
    years = tuple(sorted((*other_years, YearPosition(year, position)), key=lambda entry: entry.year))
    return TrackHistory(track_id=history.track_id, release_year=history.release_year, years=years)


def summarize(history: TrackHistory) -> HistorySummary:
    listed = [entry for entry in history.years if entry.position is not None]
    if not listed:
        return HistorySummary(len(history.years), 0, None, None, None, None)
    return HistorySummary(
        editions=len(history.years),
        appearances=len(listed),
        best=min(listed, key=lambda entry: entry.position),
        worst=max(listed, key=lambda entry: entry.position),
        average_position=round(sum(entry.position for entry in listed) / len(listed)),
        first_year=listed[0].year,
    )
