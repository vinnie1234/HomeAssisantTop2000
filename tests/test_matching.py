import pytest

from custom_components.top2000.chart import parse_edition
from custom_components.top2000.matching import TrackMatcher, artist_words, normalize_title

from .conftest import load_fixture_json


@pytest.fixture
def matcher() -> TrackMatcher:
    return TrackMatcher(parse_edition(load_fixture_json("chart.json")).tracks)


@pytest.mark.parametrize(
    ("title", "normalized"),
    [
        ("Kayleigh (Albumversie)", "kayleigh"),
        ("Lola (live)", "lola"),
        ("#1851: Stop Crying Your Heart Out", "stopcryingyourheartout"),
        ("#1898: Won't Get Fooled Again (Albumversie)", "wontgetfooledagain"),
        ("#1851: (Live)", "live"),
        ("#9 Dream", "9dream"),
        ("Mr. Brightside", "mrbrightside"),
        ("Beyoncé", "beyonce"),
        ("(I Can't Get No) Satisfaction", "icantgetnosatisfaction"),
        ("(Live)", "live"),
        ("日本語", ""),
    ],
)
def test_title_is_normalized(title, normalized):
    assert normalize_title(title) == normalized


@pytest.mark.parametrize(
    ("artist", "words"),
    [
        ("Maan, Goldband", {"maan", "goldband"}),
        ("Maan x Goldband", {"maan", "goldband"}),
        ("The Scene", {"scene"}),
        ("The The", {"the"}),
        ("Sam Fender Ft. Olivia Dean", {"sam", "fender", "olivia", "dean"}),
    ],
)
def test_artist_words(artist, words):
    assert artist_words(artist) == words


@pytest.mark.parametrize(
    ("artist", "title", "position"),
    [
        ("Queen", "I Want It All", 1363),
        ("Queen", "#1363: I Want It All", 1363),
        ("Alice In Chains", "Rooster", 1098),  # the chart says "Rooster (Albumversie)"
        ("Alice In Chains", "#1098: Rooster", 1098),
        ("Scene", "Blauw", 348),  # the chart says "The Scene"
        ("Communards", "Don't Leave Me This Way", 1459),  # the chart adds "& Sarah Jane Morris"
        ("Harry Styles", "Golden", 1334),  # two different tracks are called "Golden"
        ("HUNTR/X", "Golden", 1829),
        ("QUEEN", "i want it all", 1363),
    ],
)
def test_track_in_the_chart_is_found(matcher, artist, title, position):
    assert matcher.find(artist, title).position == position


@pytest.mark.parametrize(
    ("artist", "title"),
    [
        ("Skee Lo", "I Wish"),  # the chart has "I Wish" by Stevie Wonder
        ("All Saints", "Pure Shores"),
        ("Queen", "Nothing At All"),
        ("", "I Want It All"),
    ],
)
def test_track_that_is_not_in_the_chart_is_not_found(matcher, artist, title):
    assert matcher.find(artist, title) is None


def test_matcher_without_tracks_finds_nothing():
    assert TrackMatcher(()).find("Queen", "I Want It All") is None
