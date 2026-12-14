import json

import pytest

from custom_components.top2000.errors import Top2000DataError
from custom_components.top2000.history import parse_history, parse_track_id, summarize, with_edition
from custom_components.top2000.models import YearPosition

from .conftest import load_fixture_json


def statistics_page(next_data: dict) -> str:
    return f'<html><body><script id="__NEXT_DATA__" type="application/json">{json.dumps(next_data)}</script></body></html>'


def test_track_id_is_read_from_the_statistics_page():
    page = statistics_page({"props": {"pageProps": {"initialTrack": {"artist": "Queen", "id": 4181}}}})

    assert parse_track_id(page) == 4181


@pytest.mark.parametrize(
    "page",
    [
        "<html></html>",
        statistics_page({"props": {"pageProps": {}}}),
        statistics_page({"props": {"pageProps": {"initialTrack": {"id": "x"}}}}),
        '<script id="__NEXT_DATA__">not json</script>',
    ],
)
def test_page_without_a_track_is_refused(page):
    with pytest.raises(Top2000DataError):
        parse_track_id(page)


def test_history_has_a_position_for_every_edition_the_track_was_in():
    history = parse_history(1, load_fixture_json("positions_1.json"))

    assert history.track_id == 1
    assert history.release_year == 1975
    assert len(history.years) == 27
    assert history.years[0] == YearPosition(1999, 1)
    assert history.years[6] == YearPosition(2005, 2)


def test_edition_without_the_track_has_no_position():
    history = parse_history(4093, load_fixture_json("positions_4093.json"))

    assert history.release_year == 2001
    assert [entry.year for entry in history.years if entry.position is not None] == [2015]
    assert history.years[0] == YearPosition(1999, None)


def test_history_is_ordered_by_year():
    raw = load_fixture_json("positions_1.json")
    raw.reverse()

    years = [entry.year for entry in parse_history(1, raw).years]

    assert years == sorted(years)


def test_summary_of_a_track_that_is_always_in_the_list():
    summary = summarize(parse_history(1, load_fixture_json("positions_1.json")))

    assert summary.editions == 27
    assert summary.appearances == 27
    assert summary.best == YearPosition(1999, 1)
    assert summary.worst == YearPosition(2005, 2)
    assert summary.average_position == 1  # 22 times first and 5 times second place
    assert summary.first_year == 1999


def test_summary_of_a_track_that_was_in_the_list_once():
    summary = summarize(parse_history(4093, load_fixture_json("positions_4093.json")))

    assert summary.editions == 27
    assert summary.appearances == 1
    assert summary.best == summary.worst == YearPosition(2015, 2000)
    assert summary.average_position == 2000
    assert summary.first_year == 2015


def test_summary_of_a_track_that_was_never_in_the_list():
    history = parse_history(7, [{"name": "1999"}, {"name": "2000"}])

    summary = summarize(history)

    assert summary.appearances == 0
    assert summary.best is None and summary.worst is None
    assert summary.average_position is None and summary.first_year is None


def test_edition_on_show_is_added_when_the_statistics_do_not_have_it_yet():
    history = parse_history(1, load_fixture_json("positions_1.json"))

    extended = with_edition(history, 2026, 3)

    assert extended.years[-1] == YearPosition(2026, 3)
    assert len(extended.years) == 28
    assert len(history.years) == 27  # the original is not changed


def test_edition_on_show_replaces_what_the_statistics_say_about_that_year():
    history = parse_history(4093, load_fixture_json("positions_4093.json"))
    assert history.years[-1] == YearPosition(2025, None)  # the statistics do not have the track in 2025

    extended = with_edition(history, 2025, 1363)  # but the chart of 2025 does

    assert extended.years[-1] == YearPosition(2025, 1363)
    assert len(extended.years) == len(history.years)  # replaced, not added
    assert history.years[-1] == YearPosition(2025, None)  # the original is not changed


def test_a_year_the_track_is_not_in_can_be_added():
    history = parse_history(1, load_fixture_json("positions_1.json"))

    extended = with_edition(history, 2026, None)

    assert extended.years[-1] == YearPosition(2026, None)
    assert summarize(extended).appearances == summarize(history).appearances  # not in it, so no appearance
    assert summarize(extended).editions == summarize(history).editions + 1
