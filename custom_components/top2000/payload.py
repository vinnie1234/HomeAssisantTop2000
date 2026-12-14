"""What leaves the integration as data: the websocket feed of the card and the attributes of the sensors.

Plain data in, JSON-ready dicts out.
"""

from __future__ import annotations

from .models import DroppedOut, Edition, HistorySummary, NowPlaying, PlayedTrack, Track, TrackHistory, YearPosition


def edition_payload(edition: Edition | None, dropped_out: DroppedOut | None = None) -> dict:
    if edition is None:
        return {"edition": None}
    return {
        "edition": {
            "year": edition.year,
            "active": edition.active,
            "excel_url": edition.excel_url,
            "pdf_url": edition.pdf_url,
            "tracks": [_track_payload(track) for track in edition.tracks],
            # None: the previous edition is not available, so it is not known what dropped out
            "dropped_out": (
                {"year": dropped_out.year, "tracks": [_track_payload(track) for track in dropped_out.tracks]}
                if dropped_out
                else None
            ),
        }
    }


def dropped_out_tracks_payload(dropped_out: DroppedOut) -> list[dict]:
    """The tracks that dropped out, as the sensor shows them: how they did in the previous edition, best position first."""
    return [
        {
            "position": track.position,
            "previous_position": track.previous_position,
            "change": track.change,
            "movement": track.movement,
            "artist": track.artist,
            "title": track.title,
            "cover": track.cover_url,
            "broadcast": track.broadcast_time.isoformat() if track.broadcast_time else None,
        }
        for track in dropped_out.tracks
    ]


def now_playing_payload(now_playing: NowPlaying | None) -> dict:
    if now_playing is None:
        return {"current": None, "recent": []}
    current = now_playing.current
    return {
        "current": _played_payload(current) if current else None,
        "recent": [_played_payload(played) for played in now_playing.recent],
    }


def votes_payload(positions: dict[str, tuple[int, ...]]) -> dict:
    """The tracks each person voted for, as their positions in the edition on show."""
    return {"votes": {person: list(person_positions) for person, person_positions in positions.items()}}


def voted_tracks_payload(tracks: dict[str, tuple[Track, ...]]) -> dict[str, list[dict]]:
    """The tracks each person voted for, as the sensor shows them: the first one on the radio first.

    A track without a broadcast time comes last.
    """
    return {
        person: [
            {
                "position": track.position,
                "artist": track.artist,
                "title": track.title,
                "broadcast": track.broadcast_time.isoformat() if track.broadcast_time else None,
            }
            for track in sorted(
                person_tracks, key=lambda track: (track.broadcast_time is None, track.broadcast_time, track.position)
            )
        ]
        for person, person_tracks in tracks.items()
    }


def history_payload(history: TrackHistory, summary: HistorySummary) -> dict:
    return {
        "release_year": history.release_year,
        "years": [_year_payload(entry) for entry in history.years],
        "summary": {
            "editions": summary.editions,
            "appearances": summary.appearances,
            "best": _year_payload(summary.best) if summary.best else None,
            "worst": _year_payload(summary.worst) if summary.worst else None,
            "average_position": summary.average_position,
            "first_year": summary.first_year,
        },
    }


def _track_payload(track: Track) -> dict:
    return {
        "position": track.position,
        "previous": track.previous_position,
        "change": track.change,
        "movement": track.movement,
        "artist": track.artist,
        "title": track.title,
        "cover": track.cover_url,
        "broadcast": track.broadcast_time.isoformat() if track.broadcast_time else None,
    }


def _played_payload(played: PlayedTrack) -> dict:
    # The card has the whole chart, so the position is enough to find the rest
    top2000_track = played.top2000_track
    return {
        "artist": played.artist,
        "title": played.title,
        "started": played.started.isoformat(),
        "ended": played.ended.isoformat(),
        "image": played.image_url,
        "spotify": played.spotify_url,
        "position": top2000_track.position if top2000_track else None,
    }


def _year_payload(entry: YearPosition) -> dict:
    return {"year": entry.year, "position": entry.position}
