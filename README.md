# NPO Radio 2 Top 2000

[![GitHub release](https://img.shields.io/github/v/release/vinnie1234/HomeAssisantTop2000)](https://github.com/vinnie1234/HomeAssisantTop2000/releases)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=vinnie1234&repository=HomeAssisantTop2000&category=integration)
[![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=top2000)

The **Top 2000** of NPO Radio 2 in Home Assistant: the whole chart, statistics per track and what is playing right now.

- **The whole list**: all 2000 tracks with search, filters (new, risen, fallen), sorting and the movement since last year.
- **Statistics per track**: tap a track to see how it did in every edition since 1999, as a chart with the best, worst and average position.
- **Now playing**: the track that is on the radio, with its position in the chart. Tracks that are not in the Top 2000 are shown as such.
- **Recently played**: the last tracks, each linked to its place in the chart.
- **Next year without changes**: the newest published edition is detected by itself (see [Editions](#editions)).

> This is an unofficial integration. It is not made by or affiliated with NPO or NPO Radio 2. It reads the public data that nporadio2.nl itself uses; see [Data source](#data-source).

## Installation

You need Home Assistant (tested with 2026.2). No account and no API key are needed.

### With HACS (recommended)

1. Open **HACS**, search for **NPO Radio 2 Top 2000** and choose **Download**, then restart Home Assistant. (Or use the *Open in HACS* button above.)
2. Go to **Settings → Devices & Services → Add integration**, search for **NPO Radio 2 Top 2000** and choose the refresh interval. (Or use the *Add the integration* button above.)
3. Add the card to a dashboard, see [Dashboard card](#dashboard-card).

If HACS does not list the integration, open **HACS → ⋮ → Custom repositories**, add `https://github.com/vinnie1234/HomeAssisantTop2000` with the category **Integration**, and then follow the steps above.

### Manual installation

1. Download the latest release from the [releases page](https://github.com/vinnie1234/HomeAssisantTop2000/releases) and unpack it.
2. Copy the `custom_components/top2000` folder into the `custom_components` folder of your Home Assistant configuration, so that `custom_components/top2000/manifest.json` exists. Create the `custom_components` folder if it is not there yet.
3. Restart Home Assistant.
4. Go to **Settings → Devices & Services → Add integration** and add **NPO Radio 2 Top 2000**.
5. Add the card to a dashboard, see [Dashboard card](#dashboard-card).

The dashboard card is registered by the integration itself. You do not have to add a resource.

## Setup options

When adding the integration (and later via **Configure**) you choose:

| Option | Choices |
|---|---|
| Refresh interval | 15 - 300 seconds (default 30). How often what is playing now is fetched. The chart itself is refreshed every hour. |

Changing the option reloads the integration. Only one Top 2000 can be added.

## Dashboard card

Open a dashboard, choose **Edit dashboard → Add card** and search for **Top 2000**. Or add it in the YAML editor:

```yaml
type: custom:top2000-card
```

The text on the card is in Dutch. If the card does not show up in the list, reload the page in your browser (Ctrl+F5).

| Option | Description |
|---|---|
| `height` | Height of the list in pixels (default `560`) |

The card has two tabs:

- **Lijst** shows the full list. Search on title, artist or position, filter on *Nieuw* / *Stijgers* / *Dalers*, and sort on position, artist, title or the biggest risers and fallers. The list loads 100 tracks at a time. Tap a track for its statistics.
- **Gedraaid** shows the last 50 tracks that were played. A track that is in the Top 2000 opens its statistics.

The block at the top shows what is playing now, with a progress bar, the position in the chart, last year's position and a link to Spotify. When nothing plays (news, a presenter) it says so and shows the track that played last.

The card follows your Home Assistant theme, including dark mode. Rows and buttons can be reached with the keyboard, and the chart has a text description for screen readers.

## Entities

All entities belong to one device, **Top 2000**.

| Entity | Description |
|---|---|
| `media_player.top_2000_now_playing` | `playing` while a track plays, `idle` in between. Title, artist, cover, duration and position are filled in. It has no controls. Attributes: `top2000_position` (empty when the track is not in the chart) and `spotify_url` |
| `sensor.top_2000_position_of_the_playing_track` | The position of the track that is playing. Unknown when nothing plays or the track is not in the chart. Attributes: `artist`, `title`, `previous_position`, `change` (places gained, negative when lost) and `movement` (`new`, `risen`, `fallen` or `stale`) |
| `sensor.top_2000_edition` | The year of the edition that is loaded. Attributes: `active` (the edition is being broadcast), `tracks`, `excel_url` and `pdf_url` |

The entity ids can differ if you renamed the device or an entity.

### Automation examples

**Notify when a track from the top 10 starts:**

```yaml
alias: "Top 2000: a top 10 track"
triggers:
  - trigger: state
    entity_id: sensor.top_2000_position_of_the_playing_track
conditions:
  - condition: template
    value_template: >
      {{ trigger.to_state.state | is_number and trigger.to_state.state | int <= 10 }}
actions:
  - action: notify.notify
    data:
      title: "Top 2000"
      message: >
        #{{ trigger.to_state.state }}:
        {{ trigger.to_state.attributes.artist }} - {{ trigger.to_state.attributes.title }}
```

**Notify when a track plays that was not in last year's list:**

```yaml
triggers:
  - trigger: state
    entity_id: sensor.top_2000_position_of_the_playing_track
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.movement == 'new' }}"
actions:
  - action: notify.notify
    data:
      message: >
        New in the list at #{{ trigger.to_state.state }}:
        {{ trigger.to_state.attributes.artist }} - {{ trigger.to_state.attributes.title }}
```

**Do something while the Top 2000 is on the radio:**

```yaml
conditions:
  - condition: state
    entity_id: sensor.top_2000_edition
    attribute: active
    state: true
```

Tip: you can test a template first under **Developer tools → Template**.

## Editions

The chart of a new edition only exists once NPO has published it. Until then the card shows the previous edition.

The integration looks for the newest edition by itself: it tries this year, then the years before it (at most three), and it never goes back to an older edition than the one it already has. The chart is checked every hour, so after the publication the new list shows up within the hour. You do not have to change or update anything.

The movement of a track (`new`, `risen`, `fallen`, `stale`) is the movement since the previous edition, as given by the chart itself.

## Data source

The integration reads the data that the website of NPO Radio 2 uses itself:

- the chart of an edition (`/api/charts/npo-radio-2-top-2000-van-<year>-12-25`);
- the tracks that were played (`/api/tracks`);
- the statistics of a track (`/api/statistics/positions/track/<id>`).

These are not documented or official interfaces. They can change without notice, and then this integration needs an update. Please open an issue when something stops working. The integration only reads, sends no personal data and identifies itself with a plain user agent.

A played track is linked to its place in the chart by title and artist, because the radio and the chart do not share an id. Small differences such as a note between brackets in the title ("(Albumversie)"), accents or "feat." in the artist are ignored. A track that cannot be matched is shown as not in the chart rather than guessed.

## Development

The tests run with `pytest-homeassistant-custom-component`, which needs the Python version of the Home Assistant release it follows:

```bash
pip install -r requirements_test.txt
pytest
```

The parsing (`chart.py`, `now_playing.py`, `history.py`, `matching.py`) is plain Python without Home Assistant imports. Only `api.py` does network requests.

## License

[MIT](LICENSE)
