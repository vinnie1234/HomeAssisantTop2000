"""Who voted for which tracks. Plain data and pure functions: the storage and Home Assistant are in vote_book.py."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from .errors import Top2000DataError
from .models import Edition


@dataclass(frozen=True, slots=True)
class Votes:
    """The tracks each person voted for, per year of the edition.

    A person is the entity id of a Home Assistant person. A track is its `history_path` in the chart: that is
    different for every track of an edition (the ids of the chart are not) and it does not depend on the
    position, so a vote stays with its track when the chart is read again.
    """

    by_year: Mapping[int, Mapping[str, tuple[str, ...]]] = field(default_factory=dict)


def add_vote(votes: Votes, year: int, person: str, history_path: str) -> Votes:
    """The votes with this vote added. The same votes (not a copy) when the vote was there already."""
    paths = votes.by_year.get(year, {}).get(person, ())
    if history_path in paths:
        return votes
    return _with_paths(votes, year, person, (*paths, history_path))


def remove_vote(votes: Votes, year: int, person: str, history_path: str) -> Votes:
    """The votes without this vote. The same votes (not a copy) when there was no such vote."""
    paths = votes.by_year.get(year, {}).get(person, ())
    if history_path not in paths:
        return votes
    return _with_paths(votes, year, person, tuple(path for path in paths if path != history_path))


def voters_of(votes: Votes, year: int, history_path: str) -> tuple[str, ...]:
    """The persons who voted for this track in this year."""
    persons = votes.by_year.get(year, {})
    return tuple(sorted(person for person, paths in persons.items() if history_path in paths))


def positions_by_person(votes: Votes, edition: Edition) -> dict[str, tuple[int, ...]]:
    """The positions in this edition of the tracks each person voted for, best position first.

    Only the tracks that are in the edition count. A person without such a track is left out.
    """
    position_of = {track.history_path: track.position for track in edition.tracks}
    result: dict[str, tuple[int, ...]] = {}
    for person, paths in votes.by_year.get(edition.year, {}).items():
        positions = sorted(position_of[path] for path in paths if path in position_of)
        if positions:
            result[person] = tuple(positions)
    return result


def votes_to_storage(votes: Votes) -> dict:
    return {
        "votes": {
            str(year): {person: list(paths) for person, paths in persons.items()}
            for year, persons in votes.by_year.items()
        }
    }


def votes_from_storage(raw: object) -> Votes:
    """The votes as stored; raises Top2000DataError when what is stored is not votes."""
    try:
        by_year = {
            int(year): {person: _paths_from_storage(paths) for person, paths in persons.items()}
            for year, persons in raw["votes"].items()  # type: ignore[index]
        }
    except (KeyError, TypeError, ValueError, AttributeError) as err:
        raise Top2000DataError(f"Unexpected format of the stored votes: {err!r}") from err
    return Votes(by_year)


def _paths_from_storage(paths: object) -> tuple[str, ...]:
    if not isinstance(paths, list) or not all(isinstance(path, str) for path in paths):
        raise TypeError("the votes of a person are not a list of paths")
    return tuple(paths)


def _with_paths(votes: Votes, year: int, person: str, paths: tuple[str, ...]) -> Votes:
    persons = {**votes.by_year.get(year, {}), person: paths}
    if not paths:
        del persons[person]
    by_year = {**votes.by_year, year: persons}
    if not persons:
        del by_year[year]
    return Votes(by_year)
