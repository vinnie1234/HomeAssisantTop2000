"""Reads the tracks Radio 2 played into a NowPlaying."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from .const import BROADCAST_TIME_ZONE
from .errors import Top2000DataError
from .matching import TrackMatcher
from .models import NowPlaying, PlayedTrack

_BROADCAST_TIME_ZONE = ZoneInfo(BROADCAST_TIME_ZONE)


def parse_now_playing(raw: dict, now: datetime, matcher: TrackMatcher) -> NowPlaying:
    """Turn the answer of the tracks API into a NowPlaying.

    `now` must have a time zone. A track is playing when `now` is between its start and its end;
    in between tracks (news, a presenter) nothing is playing.
    """
    try:
        played = sorted(
            (_parse_played_track(item, matcher) for item in raw["data"]),
            key=lambda track: track.started,
            reverse=True,
        )
    except (KeyError, TypeError, ValueError) as err:
        raise Top2000DataError(f"Unexpected format of the played tracks: {err!r}") from err

    newest = played[0] if played else None
    current = newest if newest is not None and newest.started <= now < newest.ended else None
    return NowPlaying(current=current, recent=tuple(played), updated=now)


def _parse_played_track(item: dict, matcher: TrackMatcher) -> PlayedTrack:
    artist = item["artist"]
    title = item["title"]
    return PlayedTrack(
        artist=artist,
        title=title,
        started=_local_time(item["startdatetime"]),
        ended=_local_time(item["enddatetime"]),
        image_url=item.get("image_url_400x400"),
        spotify_url=item.get("spotify_url"),
        top2000_track=matcher.find(artist, title),
    )


def _local_time(text: str) -> datetime:
    """'2026-12-09T12:19:27' is Dutch local time."""
    return datetime.fromisoformat(text).replace(tzinfo=_BROADCAST_TIME_ZONE)
