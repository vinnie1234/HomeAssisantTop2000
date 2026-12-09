from datetime import timedelta

DOMAIN = "top2000"

BASE_URL = "https://www.nporadio2.nl"
# The edition of a year is published as "...-van-<year>-12-25"; the API answers HTTP 500 until it is published
CHART_URL = BASE_URL + "/api/charts/npo-radio-2-top-2000-van-{year}-12-25"
# The tracks Radio 2 played last, newest first
PLAYED_TRACKS_URL = BASE_URL + "/api/tracks"
# How a track did in every edition (the id is the one of the statistics, not the one of the chart)
STATISTICS_POSITIONS_URL = BASE_URL + "/api/statistics/positions/track/{track_id}"

# The times of the played tracks have no offset; they are Dutch local time
BROADCAST_TIME_ZONE = "Europe/Amsterdam"

CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 30  # seconds, how often "now playing" is fetched
MIN_SCAN_INTERVAL = 15
MAX_SCAN_INTERVAL = 300

# Which edition to show. Both follow the calendar by themselves: nothing has to be changed when a year ends.
CONF_EDITION = "edition"
EDITION_THIS_YEAR = "this_year"  # the newest edition: of this year, or of last year as long as this year's is not published
EDITION_LAST_YEAR = "last_year"  # the edition of the year before this year
DEFAULT_EDITION = EDITION_THIS_YEAR

CHART_REFRESH_INTERVAL = timedelta(hours=1)
CHART_RETRY_INTERVAL = timedelta(minutes=5)
# Editions to look for, counting back from the current year (the newest is not always published yet)
EDITIONS_TO_TRY = 3

# How a track moved compared with the previous edition
MOVEMENT_NEW = "new"
MOVEMENT_RISEN = "risen"
MOVEMENT_FALLEN = "fallen"
MOVEMENT_STALE = "stale"

VOTES_STORAGE_KEY = f"{DOMAIN}.votes"
VOTES_STORAGE_VERSION = 1
PERSON_PREFIX = "person."  # the entity ids of the persons of Home Assistant

SIGNAL_READY = f"{DOMAIN}_ready"
