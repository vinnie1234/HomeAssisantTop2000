"""The data of the integration. Models only hold data; the logic that fills and uses them lives next to them."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from .const import MOVEMENT_FALLEN, MOVEMENT_NEW, MOVEMENT_RISEN, MOVEMENT_STALE


@dataclass(frozen=True, slots=True)
class Track:
    """One position of an edition of the Top 2000."""

    position: int
    previous_position: int | None  # None: the track was not in the previous edition
    artist: str
    title: str
    cover_url: str | None
    history_path: str  # path of the statistics page of the track on nporadio2.nl
    broadcast_time: datetime | None  # when the track is (was) on the radio

    @property
    def change(self) -> int | None:
        """Places gained (positive) or lost (negative) since the previous edition."""
        if self.previous_position is None:
            return None
        return self.previous_position - self.position

    @property
    def movement(self) -> str:
        change = self.change
        if change is None:
            return MOVEMENT_NEW
        if change > 0:
            return MOVEMENT_RISEN
        if change < 0:
            return MOVEMENT_FALLEN
        return MOVEMENT_STALE


@dataclass(frozen=True, slots=True)
class Edition:
    """The Top 2000 of one year."""

    chart_date: date
    slug: str
    active: bool  # the edition is on the radio right now
    tracks: tuple[Track, ...]  # ordered by position
    excel_url: str | None
    pdf_url: str | None

    @property
    def year(self) -> int:
        return self.chart_date.year

    @property
    def starts_at(self) -> datetime | None:
        """When the first track of the edition is on the radio; None when the chart has no broadcast times."""
        return min((track.broadcast_time for track in self.tracks if track.broadcast_time), default=None)

    @property
    def ends_at(self) -> datetime | None:
        """When the last track of the edition (the number one) is on the radio; None without broadcast times."""
        return max((track.broadcast_time for track in self.tracks if track.broadcast_time), default=None)


@dataclass(frozen=True, slots=True)
class DroppedOut:
    """The tracks that were in the previous edition and are not in the edition on show."""

    year: int  # the previous edition
    tracks: tuple[Track, ...]  # as they were in that edition (its positions, its movement), ordered by position


@dataclass(frozen=True, slots=True)
class PlayedTrack:
    """A track Radio 2 played."""

    artist: str
    title: str
    started: datetime
    ended: datetime
    image_url: str | None
    spotify_url: str | None
    top2000_track: Track | None  # the position in the Top 2000, None when it is not in the list


@dataclass(frozen=True, slots=True)
class NowPlaying:
    current: PlayedTrack | None  # the track that is playing at `updated`
    recent: tuple[PlayedTrack, ...]  # newest first, includes the current track
    updated: datetime


@dataclass(frozen=True, slots=True)
class YearPosition:
    year: int
    position: int | None  # None: not in the list that year


@dataclass(frozen=True, slots=True)
class TrackHistory:
    """How a track did in the editions, oldest first."""

    track_id: int  # the id in the statistics of nporadio2.nl
    release_year: int | None
    years: tuple[YearPosition, ...]


@dataclass(frozen=True, slots=True)
class HistorySummary:
    editions: int  # editions the statistics cover
    appearances: int  # editions the track was in
    best: YearPosition | None
    worst: YearPosition | None
    average_position: int | None
    first_year: int | None
