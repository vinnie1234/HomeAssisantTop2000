from datetime import UTC, datetime

import pytest

from custom_components.top2000.chart import parse_edition
from custom_components.top2000.errors import Top2000DataError
from custom_components.top2000.matching import TrackMatcher
from custom_components.top2000.now_playing import parse_now_playing

from .conftest import load_fixture_json


@pytest.fixture
def matcher() -> TrackMatcher:
    return TrackMatcher(parse_edition(load_fixture_json("chart.json")).tracks)


def at(hour: int, minute: int, second: int = 0) -> datetime:
    """A moment on 9 December 2026 in UTC; Amsterdam is one hour ahead."""
    return datetime(2026, 12, 9, hour, minute, second, tzinfo=UTC)


def test_track_is_playing_between_its_start_and_its_end(matcher):
    # History Repeating plays from 12:19:27 to 12:23:27 Amsterdam time = 11:19:27 to 11:23:27 UTC
    now_playing = parse_now_playing(load_fixture_json("played_tracks.json"), at(11, 21), matcher)

    assert now_playing.current.title == "History Repeating"
    assert now_playing.current.started == datetime(2026, 12, 9, 11, 19, 27, tzinfo=UTC)
    assert now_playing.current.ended == datetime(2026, 12, 9, 11, 23, 27, tzinfo=UTC)
    assert now_playing.updated == at(11, 21)


@pytest.mark.parametrize("now", [at(11, 19, 26), at(11, 23, 27), at(15, 0)])
def test_nothing_is_playing_outside_the_newest_track(matcher, now):
    now_playing = parse_now_playing(load_fixture_json("played_tracks.json"), now, matcher)

    assert now_playing.current is None
    assert now_playing.recent[0].title == "History Repeating"


def test_recent_tracks_are_newest_first_whatever_the_order_of_the_answer(matcher):
    raw = load_fixture_json("played_tracks.json")
    raw["data"].reverse()

    now_playing = parse_now_playing(raw, at(11, 21), matcher)

    started = [played.started for played in now_playing.recent]
    assert started == sorted(started, reverse=True)
    assert now_playing.current.title == "History Repeating"


def test_played_tracks_get_their_position_in_the_chart(matcher):
    now_playing = parse_now_playing(load_fixture_json("played_tracks.json"), at(11, 21), matcher)

    positions = {played.title: played.top2000_track and played.top2000_track.position for played in now_playing.recent}

    assert positions["I Want It All"] == 1363
    assert positions["Blauw"] == 348
    assert positions["Pure Shores"] is None


def test_nothing_played_means_nothing_is_playing(matcher):
    now_playing = parse_now_playing({"data": []}, at(11, 21), matcher)

    assert now_playing.current is None
    assert now_playing.recent == ()


@pytest.mark.parametrize("broken", [{}, {"data": [{"artist": "Queen"}]}, {"data": [None]}])
def test_something_that_is_not_a_list_of_played_tracks_is_refused(matcher, broken):
    with pytest.raises(Top2000DataError):
        parse_now_playing(broken, at(11, 21), matcher)
