"""Helpers shared by the tests that run the integration inside Home Assistant."""

import copy
from datetime import datetime, timedelta
import re
from zoneinfo import ZoneInfo

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.top2000.chart import parse_edition
from custom_components.top2000.const import CONF_EDITION, CONF_SCAN_INTERVAL, DOMAIN

from .conftest import load_fixture_json

SITE = "https://www.nporadio2.nl"
PLAYED_TRACKS_URL = f"{SITE}/api/tracks"
FIRST_TRACK_PAGE_URL = f"{SITE}/top2000/statistieken/door-de-jaren-heen/queen/bohemian-rhapsody"
FIRST_TRACK_POSITIONS_URL = f"{SITE}/api/statistics/positions/track/1"

# The tests do not depend on the date they run on: the newest edition that can exist is the one of this year,
# and the statistics fixtures end in 2025
THIS_YEAR = dt_util.now().year
LAST_YEAR = THIS_YEAR - 1

# How far into the newest track of the played-tracks fixture "now" is by default
DEFAULT_SECONDS_PLAYED = 93
TRACK_SECONDS = 240

_AMSTERDAM = ZoneInfo("Europe/Amsterdam")


def chart_url(year: int) -> str:
    return f"{SITE}/api/charts/npo-radio-2-top-2000-van-{year}-12-25"


def chart_of(year: int) -> dict:
    """The chart fixture (the edition of 2025) as the edition of another year."""
    chart = copy.deepcopy(load_fixture_json("chart.json"))
    chart["chartDate"] = f"{year}-12-25 00:00:00"
    chart["slug"] = f"npo-radio-2-top-2000-van-{year}-12-25"
    return chart


# What the fixture chart has not taken along from the edition before it: (position, position the edition before that, artist, title)
DROPPED_OUT_TRACKS = (
    (3, 9, "Fleetwood Mac", "Dreams"),
    (1500, 0, "Pointer Sisters", "I'm So Excited"),
)


def history_path_of(artist: str, title: str) -> str:
    def slug(text: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

    return f"/top2000/statistieken/door-de-jaren-heen/{slug(artist)}/{slug(title)}"


def previous_chart_of(year: int) -> dict:
    """The chart of the edition before the fixture's: the tracks the fixture names as its previous positions (each at
    that position), and the tracks in DROPPED_OUT_TRACKS, which the fixture does not have."""
    chart = chart_of(year)
    template = chart["positions"][0]
    kept = [
        (item["position"]["previous"], 0, item["track"]["artist"], item["track"]["title"])
        for item in load_fixture_json("chart.json")["positions"]
        if item["position"]["previous"]
    ]
    chart["positions"] = [_chart_item(template, *entry) for entry in (*kept, *DROPPED_OUT_TRACKS)]
    return chart


def _chart_item(template: dict, position: int, previous: int, artist: str, title: str) -> dict:
    item = copy.deepcopy(template)
    item["position"] = {"current": position, "previous": previous, "label": "", "type": "new" if not previous else "stale"}
    item["track"].update(artist=artist, title=title, historyUrl=history_path_of(artist, title))
    return item


def fixture_history_path(position: int) -> str:
    """The statistics path (what a vote is kept by) of the track at this position of the fixture chart."""
    edition = parse_edition(load_fixture_json("chart.json"))
    return next(track.history_path for track in edition.tracks if track.position == position)


def played_tracks_at(now: datetime, *, newest_started_ago: timedelta = timedelta(seconds=DEFAULT_SECONDS_PLAYED)) -> dict:
    """The played-tracks fixture moved in time, so that its newest track started `newest_started_ago` before `now`."""
    raw = copy.deepcopy(load_fixture_json("played_tracks.json"))
    newest_start = datetime.fromisoformat(raw["data"][0]["startdatetime"]).replace(tzinfo=_AMSTERDAM)
    shift = (now - newest_started_ago) - newest_start
    for item in raw["data"]:
        for key in ("startdatetime", "enddatetime"):
            moved = datetime.fromisoformat(item[key]).replace(tzinfo=_AMSTERDAM) + shift
            item[key] = moved.astimezone(_AMSTERDAM).replace(tzinfo=None).isoformat()
    return raw


def statistics_page(track_id: int) -> str:
    return (
        '<html><script id="__NEXT_DATA__" type="application/json">'
        f'{{"props": {{"pageProps": {{"initialTrack": {{"id": {track_id}}}}}}}}}'
        "</script></html>"
    )


def mock_nporadio2(
    aioclient_mock: AiohttpClientMocker,
    *,
    published: tuple[int, ...] = (LAST_YEAR,),
    played: dict | None = None,
    played_status: int = 200,
    chart_exc: Exception | None = None,
    charts: dict[int, dict | Exception] | None = None,
) -> None:
    """The site as it is now. Starts over every time, so a test can change what the site answers.

    `published`: the years of which the chart is published; the API answers 500 for the others.
    `played`: the played tracks, by default the newest track started 93 seconds ago.
    `chart_exc`: every chart request fails with this.
    `charts`: what a year answers instead of the fixture chart: a chart, or the exception the request fails with.
    """
    aioclient_mock.clear_requests()
    charts = charts or {}
    for year in range(THIS_YEAR - 5, THIS_YEAR + 3):
        answer = charts.get(year)
        if chart_exc is not None:
            aioclient_mock.get(chart_url(year), exc=chart_exc)
        elif isinstance(answer, Exception):
            aioclient_mock.get(chart_url(year), exc=answer)
        elif year in published:
            aioclient_mock.get(chart_url(year), json=answer or chart_of(year))
        else:
            aioclient_mock.get(chart_url(year), status=500, json={"error": True})
    aioclient_mock.get(
        PLAYED_TRACKS_URL,
        status=played_status,
        json=played if played is not None else played_tracks_at(dt_util.utcnow()),
    )
    aioclient_mock.get(FIRST_TRACK_PAGE_URL, text=statistics_page(1))
    aioclient_mock.get(FIRST_TRACK_POSITIONS_URL, json=load_fixture_json("positions_1.json"))


async def setup_integration(
    hass: HomeAssistant, scan_interval: int = 30, edition: str | None = None
) -> MockConfigEntry:
    """Set the integration up. `edition` is the choice of the edition; without it the entry has none, like one
    that was made before the choice existed."""
    options = {CONF_SCAN_INTERVAL: scan_interval, **({CONF_EDITION: edition} if edition else {})}
    entry = MockConfigEntry(domain=DOMAIN, title="Top 2000", data={}, options=options)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def entity_id(hass: HomeAssistant, entry: MockConfigEntry, platform: str, key: str) -> str:
    """The entity id of an entity of the integration, found by its unique id."""
    found = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")
    assert found is not None, f"no {platform} entity {key}"
    return found
