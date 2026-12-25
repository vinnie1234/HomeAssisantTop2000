"""Finds the Top 2000 position of a track that Radio 2 played.

The radio and the chart do not spell tracks the same way ("Kayleigh" and "Kayleigh (Albumversie)",
"Maan, Goldband" and "Maan x Goldband", "Communards" and "The Communards & Sarah Jane Morris"),
so tracks are compared on a normalised title and on the words of the artist.
"""

from __future__ import annotations

from collections.abc import Iterable
import re
import unicodedata

from .models import Track

# Words that join or decorate artist names without telling artists apart
_ARTIST_FILLER = frozenset({"the", "and", "en", "ft", "feat", "featuring", "vs", "x", "with", "met"})
# A version note at the end of a title: "(Albumversie)", "(Live)", "(Remastered 2011)"
_TRAILING_NOTE = re.compile(r"\s*\([^)]*\)\s*$")
# During the broadcast, Radio 2 prefixes the played track title with its position, e.g. "#1851: Stop Crying Your Heart Out"
_LEADING_POSITION = re.compile(r"^\s*#\d+\s*:\s*")


def _plain(text: str) -> str:
    """Lower case without accents."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def normalize_title(title: str) -> str:
    """'Kayleigh (Albumversie)' -> 'kayleigh'. Empty when nothing usable is left."""
    without_position = _LEADING_POSITION.sub("", title)
    without_note = _TRAILING_NOTE.sub("", without_position)
    # A title that is nothing but a note, such as "(Live)", keeps it
    return re.sub(r"[^a-z0-9]+", "", _plain(without_note or without_position))


def artist_words(artist: str) -> frozenset[str]:
    """The words that identify an artist; 'The The' keeps its filler words because nothing else is left."""
    words = re.findall(r"[a-z0-9]+", _plain(artist))
    return frozenset(word for word in words if word not in _ARTIST_FILLER) or frozenset(words)


def _same_artist(first: frozenset[str], second: frozenset[str]) -> bool:
    """One artist's words are all in the other's: 'Communards' in 'The Communards & Sarah Jane Morris'."""
    return bool(first) and bool(second) and (first <= second or second <= first)


class TrackMatcher:
    """Finds the chart entry of a played track. Built once per edition and never changed."""

    def __init__(self, tracks: Iterable[Track]) -> None:
        by_title: dict[str, list[tuple[frozenset[str], Track]]] = {}
        for track in tracks:
            key = normalize_title(track.title)
            if key:
                by_title.setdefault(key, []).append((artist_words(track.artist), track))
        self._by_title = by_title

    def find(self, artist: str, title: str) -> Track | None:
        """The track with this title by this artist, None when it is not in the chart."""
        words = artist_words(artist)
        for candidate_words, track in self._by_title.get(normalize_title(title), ()):
            if _same_artist(words, candidate_words):
                return track
        return None
