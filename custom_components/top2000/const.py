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

CHART_REFRESH_INTERVAL = timedelta(hours=1)
CHART_RETRY_INTERVAL = timedelta(minutes=5)
# Editions to look for, counting back from the current year (the newest is not always published yet)
EDITIONS_TO_TRY = 3

# How a track moved compared with the previous edition
MOVEMENT_NEW = "new"
MOVEMENT_RISEN = "risen"
MOVEMENT_FALLEN = "fallen"
MOVEMENT_STALE = "stale"

SIGNAL_READY = f"{DOMAIN}_ready"
