import pytest

from custom_components.top2000.chart import parse_edition
from custom_components.top2000.errors import Top2000DataError
from custom_components.top2000.votes import (
    Votes,
    add_vote,
    positions_by_person,
    remove_vote,
    voted_tracks_by_person,
    voters_of,
    votes_from_storage,
    votes_to_storage,
)

from .common import fixture_history_path as history_path_at
from .conftest import load_fixture_json

# The fixture chart is the edition of 2025; these tracks are in it
BOHEMIAN = "/top2000/statistieken/door-de-jaren-heen/queen/bohemian-rhapsody"
YEAR = 2025
VINCENT = "person.vincent"
ANNA = "person.anna"


def edition():
    return parse_edition(load_fixture_json("chart.json"))


def test_a_vote_is_added_for_a_person():
    votes = add_vote(Votes(), YEAR, VINCENT, BOHEMIAN)

    assert voters_of(votes, YEAR, BOHEMIAN) == (VINCENT,)


def test_adding_a_vote_does_not_change_the_votes_it_started_from():
    before = Votes()

    add_vote(before, YEAR, VINCENT, BOHEMIAN)

    assert before.by_year == {}


def test_the_same_vote_twice_changes_nothing():
    votes = add_vote(Votes(), YEAR, VINCENT, BOHEMIAN)

    assert add_vote(votes, YEAR, VINCENT, BOHEMIAN) is votes


def test_persons_vote_for_the_same_track_independently():
    votes = add_vote(add_vote(Votes(), YEAR, VINCENT, BOHEMIAN), YEAR, ANNA, BOHEMIAN)

    assert voters_of(votes, YEAR, BOHEMIAN) == (ANNA, VINCENT)  # in order of their names, not of voting
    assert voters_of(remove_vote(votes, YEAR, ANNA, BOHEMIAN), YEAR, BOHEMIAN) == (VINCENT,)


def test_a_vote_is_for_one_edition_only():
    votes = add_vote(Votes(), YEAR - 1, VINCENT, BOHEMIAN)

    assert voters_of(votes, YEAR, BOHEMIAN) == ()
    assert positions_by_person(votes, edition()) == {}


def test_removing_a_vote():
    other = history_path_at(2)
    votes = add_vote(add_vote(Votes(), YEAR, VINCENT, BOHEMIAN), YEAR, VINCENT, other)

    votes = remove_vote(votes, YEAR, VINCENT, BOHEMIAN)

    assert voters_of(votes, YEAR, BOHEMIAN) == ()
    assert voters_of(votes, YEAR, other) == (VINCENT,)


def test_removing_a_vote_that_is_not_there_changes_nothing():
    votes = add_vote(Votes(), YEAR, VINCENT, BOHEMIAN)

    assert remove_vote(votes, YEAR, ANNA, BOHEMIAN) is votes
    assert remove_vote(votes, YEAR, VINCENT, history_path_at(2)) is votes


def test_the_last_vote_removed_leaves_nothing_behind():
    votes = remove_vote(add_vote(Votes(), YEAR, VINCENT, BOHEMIAN), YEAR, VINCENT, BOHEMIAN)

    assert votes.by_year == {}


def test_positions_are_the_positions_in_the_edition_best_first():
    votes = Votes()
    for position in (1363, 1, 348):  # not in the order of the chart
        votes = add_vote(votes, YEAR, VINCENT, history_path_at(position))
    votes = add_vote(votes, YEAR, ANNA, history_path_at(2))

    assert positions_by_person(votes, edition()) == {VINCENT: (1, 348, 1363), ANNA: (2,)}


def test_the_voted_tracks_are_the_tracks_of_the_edition_best_first():
    votes = Votes()
    for position in (1363, 1, 348):
        votes = add_vote(votes, YEAR, VINCENT, history_path_at(position))

    tracks = voted_tracks_by_person(votes, edition())

    assert [track.position for track in tracks[VINCENT]] == [1, 348, 1363]
    assert [track.title for track in tracks[VINCENT]] == ["Bohemian Rhapsody", "Blauw", "I Want It All"]


def test_a_vote_for_a_track_that_is_not_in_the_edition_has_no_position():
    votes = add_vote(add_vote(Votes(), YEAR, VINCENT, BOHEMIAN), YEAR, ANNA, "/top2000/statistieken/nobody/nothing")

    assert positions_by_person(votes, edition()) == {VINCENT: (1,)}  # Anna has nothing left to show


def test_votes_are_stored_and_read_again():
    votes = add_vote(add_vote(Votes(), YEAR, VINCENT, BOHEMIAN), YEAR - 1, ANNA, history_path_at(2))

    stored = votes_to_storage(votes)

    assert stored == {"votes": {"2025": {VINCENT: [BOHEMIAN]}, "2024": {ANNA: [history_path_at(2)]}}}
    assert votes_from_storage(stored) == votes


@pytest.mark.parametrize(
    "stored",
    [
        None,
        {},
        {"votes": []},
        {"votes": {"twenty": {VINCENT: [BOHEMIAN]}}},
        {"votes": {"2025": [BOHEMIAN]}},
        {"votes": {"2025": {VINCENT: BOHEMIAN}}},  # a string, not a list of paths
        {"votes": {"2025": {VINCENT: [1]}}},
    ],
)
def test_stored_votes_that_are_not_votes_are_refused(stored):
    with pytest.raises(Top2000DataError):
        votes_from_storage(stored)
