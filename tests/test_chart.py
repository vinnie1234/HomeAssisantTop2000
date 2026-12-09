from datetime import date

import pytest

from custom_components.top2000.chart import parse_edition
from custom_components.top2000.const import MOVEMENT_FALLEN, MOVEMENT_NEW, MOVEMENT_RISEN, MOVEMENT_STALE
from custom_components.top2000.errors import Top2000DataError

from .conftest import load_fixture_json


def test_edition_is_read_from_the_chart():
    edition = parse_edition(load_fixture_json("chart.json"))

    assert edition.year == 2025
    assert edition.chart_date == date(2025, 12, 25)
    assert edition.slug == "npo-radio-2-top-2000-van-2025-12-25"
    assert edition.active is False
    assert edition.excel_url.endswith(".xls?v=1765830938")
    assert edition.pdf_url.endswith(".pdf?v=1765831780")


def test_tracks_are_ordered_by_position():
    raw = load_fixture_json("chart.json")
    raw["positions"].reverse()

    edition = parse_edition(raw)

    positions = [track.position for track in edition.tracks]
    assert positions == sorted(positions)


def test_track_is_read_from_the_chart():
    edition = parse_edition(load_fixture_json("chart.json"))

    track = edition.tracks[0]

    assert (track.position, track.artist, track.title) == (1, "Queen", "Bohemian Rhapsody")
    assert track.history_path == "/top2000/statistieken/door-de-jaren-heen/queen/bohemian-rhapsody"
    assert track.cover_url.startswith("https://")
    assert track.broadcast_time.isoformat() == "2025-12-31T23:51:03+01:00"


@pytest.mark.parametrize(
    ("position", "previous", "change", "movement"),
    [
        (2, 5, 3, MOVEMENT_RISEN),
        (1, 1, 0, MOVEMENT_STALE),
        (2000, 1985, -15, MOVEMENT_FALLEN),
        (1829, None, None, MOVEMENT_NEW),
    ],
)
def test_movement_is_derived_from_the_previous_position(position, previous, change, movement):
    edition = parse_edition(load_fixture_json("chart.json"))

    track = next(track for track in edition.tracks if track.position == position)

    assert track.previous_position == previous
    assert track.change == change
    assert track.movement == movement


def test_edition_runs_from_the_first_to_the_last_broadcast():
    edition = parse_edition(load_fixture_json("chart.json"))

    assert edition.starts_at.isoformat() == "2025-12-25T00:02:00+01:00"  # number 2000
    assert edition.ends_at.isoformat() == "2025-12-31T23:51:03+01:00"  # number 1


def test_edition_without_broadcast_times_has_no_start_and_end():
    raw = load_fixture_json("chart.json")
    for item in raw["positions"]:
        del item["broadcastTime"]

    edition = parse_edition(raw)

    assert (edition.starts_at, edition.ends_at) == (None, None)


def test_track_without_broadcast_time_has_none():
    raw = load_fixture_json("chart.json")
    del raw["positions"][0]["broadcastTime"]

    assert parse_edition(raw).tracks[0].broadcast_time is None


@pytest.mark.parametrize(
    "broken",
    [
        {},
        {"positions": []},
        {"chartDate": "2025-12-25 00:00:00", "slug": "x", "editionIsActive": False, "positions": [{"position": {}}]},
        {"chartDate": "not a date", "slug": "x", "editionIsActive": False, "positions": [1]},
    ],
)
def test_something_that_is_not_a_chart_is_refused(broken):
    with pytest.raises(Top2000DataError):
        parse_edition(broken)
