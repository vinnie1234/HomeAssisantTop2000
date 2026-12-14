"""Reads the chart of nporadio2.nl into an Edition."""

from __future__ import annotations

from datetime import date, datetime

from .errors import Top2000DataError
from .models import DroppedOut, Edition, Track


def parse_edition(raw: dict) -> Edition:
    """Turn the answer of the chart API into an Edition; raises Top2000DataError when it is not a chart."""
    try:
        tracks = tuple(sorted((_parse_track(item) for item in raw["positions"]), key=lambda t: t.position))
        downloads = raw.get("downloadUrls") or {}
        edition = Edition(
            chart_date=date.fromisoformat(raw["chartDate"][:10]),
            slug=raw["slug"],
            active=bool(raw["editionIsActive"]),
            tracks=tracks,
            excel_url=downloads.get("excelUrl"),
            pdf_url=downloads.get("pdfUrl"),
        )
    except (KeyError, TypeError, ValueError) as err:
        raise Top2000DataError(f"Unexpected format of the Top 2000 chart: {err!r}") from err
    if not tracks:
        raise Top2000DataError("The Top 2000 chart has no positions")
    return edition


def find_dropped_out(previous: Edition, edition: Edition) -> DroppedOut:
    """The tracks of the previous edition that are not in this one.

    Every track of a chart names the position it had in the previous edition, so a position that no track names any
    more is a track that dropped out. Names and ids cannot be compared: the same track has other ids in other editions.
    """
    kept = {track.previous_position for track in edition.tracks if track.previous_position is not None}
    return DroppedOut(year=previous.year, tracks=tuple(track for track in previous.tracks if track.position not in kept))


def _parse_track(item: dict) -> Track:
    position = item["position"]
    track = item["track"]
    broadcast_time = item.get("broadcastTime")
    return Track(
        position=position["current"],
        # The API says 0 for a track that was not in the previous edition
        previous_position=position["previous"] or None,
        artist=track["artist"],
        title=track["title"],
        cover_url=track.get("coverUrl"),
        history_path=track["historyUrl"],
        broadcast_time=datetime.fromisoformat(broadcast_time) if broadcast_time else None,
    )
