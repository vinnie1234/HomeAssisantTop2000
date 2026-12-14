# NPO Radio 2 Top 2000

[![GitHub release](https://img.shields.io/github/v/release/vinnie1234/HomeAssisantTop2000)](https://github.com/vinnie1234/HomeAssisantTop2000/releases)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=vinnie1234&repository=HomeAssisantTop2000&category=integration)
[![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=top2000)

The **Top 2000** of NPO Radio 2 in Home Assistant: the whole chart, statistics per track and what is playing right now.

- **The whole list**: all 2000 tracks with search, filters (new, risen, fallen), sorting and the movement since last year.
- **Statistics per track**: tap a track to see how it did in every edition since 1999, as a chart with the best, worst and average position.
- **Now playing**: the track that is on the radio, with its position in the chart. Tracks that are not in the Top 2000 are shown as such.
- **Recently played**: the last tracks, each linked to its place in the chart.
- **Your votes**: mark the tracks a person voted for. Only tracks that are in the list can be added, and you see at once when one of them is on the radio (see [Votes](#votes)).
- **This year or last year**: choose which edition you want to see. The right year is picked by itself, also when a new year starts (see [Editions](#editions)).

## Screenshots

| | |
|---|---|
| ![The list with what is playing now](docs/screenshots/list.jpg) | ![Statistics of a track and who voted for it](docs/screenshots/detail.jpg) |
| *The list: what is playing now, search, filters and the people who voted for a track* | *A track: the position in every edition, and who voted for it* |
| ![The votes per person](docs/screenshots/votes.jpg) | ![Dark theme](docs/screenshots/dark.jpg) |
| *The tracks each person voted for, with their position in the list* | *The recently played tracks in a dark theme* |

*Screenshots use the real list of 2025 in a test page. The people and their votes are made up, what is playing is a moment of the radio that is played again, and only the statistics of #1 are real. The layout in Home Assistant follows your theme.*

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
| Edition | **This year** (default): the newest edition, so last year's list until this year's is published. Or **Last year**: always the list of the year before this one. See [Editions](#editions). |
| Refresh interval | 15 - 300 seconds (default 30). How often what is playing now is fetched. The chart itself is refreshed every hour. |

Changing an option reloads the integration. Only one Top 2000 can be added.

## Dashboard card

Open a dashboard, choose **Edit dashboard → Add card** and search for **Top 2000**. Or add it in the YAML editor:

```yaml
type: custom:top2000-card
```

The text on the card is in Dutch. If the card does not show up in the list, reload the page in your browser (Ctrl+F5).

| Option | Description |
|---|---|
| `height` | Height of the list in pixels (default `560`) |

The card has four tabs:

- **Lijst** shows the full list. Search on title, artist or position, filter on *Nieuw* / *Stijgers* / *Dalers*, and sort on position, artist, title or the biggest risers and fallers. The list loads 100 tracks at a time. Tap a track for its statistics.
- **Uit de lijst** shows the tracks that were in the list of the previous edition and are not in this one any more. It has the same search, filters and sorting. Position, arrow and broadcast time are those of the previous edition: how the track did there. Tap a track for its statistics, which end with the open circle of the edition it dropped out of. See [Dropped out](#dropped-out).
- **Gedraaid** shows the last 50 tracks that were played. A track that is in the Top 2000 opens its statistics.
- **Stemmen** shows, per person, the tracks they voted for. See [Votes](#votes).

The block at the top shows what is playing now, with a progress bar, the position in the chart, last year's position and a link to Spotify. When someone voted for the track it says so ("Stem van Anna"). When nothing plays (news, a presenter) it says so and shows the track that played last.

The card follows your Home Assistant theme, including dark mode. Rows and buttons can be reached with the keyboard, and the chart has a text description for screen readers.

## Votes

Keep track of the tracks you (or someone in the house) voted for in the Top 2000, and see how they ended up in the list.

1. Open a track in the card (tap it in the list).
2. Under **Gestemd door** tap the name of a person to add the vote. Tap it again to remove it.
3. The track now has a mark in the list, and all tracks of a person are together on the **Stemmen** tab, with their position.

- A person is a person of Home Assistant (**Settings → People**). Create a person there first if you want to use someone who is not in the list.
- Only tracks that are in the list of the edition on show can get a vote. That is also checked by the integration itself, not only by the card.
- Votes belong to an edition. When a new edition is shown it starts without votes, and the votes of the earlier edition are kept for when you show that edition again.
- Everyone who can open the card can add and remove votes.
- The votes are saved by Home Assistant (in `.storage/top2000.votes`), so they stay when Home Assistant restarts or the integration is reloaded. They are removed together with the integration.

Automations can use the votes too: see the attribute `voted_by` of the entities below.

## Dropped out

The tracks that were in last year's list and are not in this year's list. The integration loads the edition before the one on show (once, it does not change any more) and compares the two. Every track of a chart says which position it had in the previous edition, so a position in the previous edition that no track names any more is a track that dropped out. Names and ids are not compared, because the same track has different ids in different editions.

- Each track keeps how it did in the previous edition: its position there, the position the edition before that (and so the arrow), and when it was on the radio.
- When the previous edition is not available (not published, or the request failed) it is not known what dropped out: the sensor is `unknown` and the tab says so. The next hourly update tries again.
- It follows the edition on show: with **Last year** chosen it is what dropped out between the year before last year and last year.

## Entities

All entities belong to one device, **Top 2000**.

| Entity | Description |
|---|---|
| `media_player.top_2000_now_playing` | `playing` while a track plays, `idle` in between. Title, artist, cover, duration and position are filled in. It has no controls. Attributes: `top2000_position` (empty when the track is not in the chart), `voted_by` (the persons who voted for the track, as entity ids) and `spotify_url` |
| `sensor.top_2000_position_of_the_playing_track` | The position of the track that is playing. Unknown when nothing plays or the track is not in the chart. Attributes: `artist`, `title`, `previous_position`, `change` (places gained, negative when lost), `movement` (`new`, `risen`, `fallen` or `stale`) and `voted_by` |
| `sensor.top_2000_edition` | The year of the edition that is loaded. Attributes: `active` (the edition is being broadcast), `tracks`, `starts_at` and `ends_at` (when the first and the last track are on the radio, empty without broadcast times), `excel_url` and `pdf_url` |
| `sensor.top_2000_dropped_out` | The number of tracks of the previous edition that are not in the edition on show. Unknown when the previous edition is not available. Attributes: `year` (the edition on show), `previous_year` and `tracks`: the tracks that dropped out, best position first, each with `position` (in the previous edition), `previous_position` (the edition before that, empty for a new entry), `change`, `movement`, `artist`, `title`, `cover` and `broadcast` (when it was on the radio in the previous edition). `tracks` is not kept in the database |
| `sensor.top_2000_votes` | The number of votes for the edition on show. Attributes: `year` and `persons`: for each person (entity id) the tracks they voted for, the first one on the radio first, each with `position`, `artist`, `title` and `broadcast` (when it is on the radio) |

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

**Tell a person when a track they voted for is on the radio:**

```yaml
alias: "Top 2000: a track Anna voted for"
triggers:
  - trigger: state
    entity_id: sensor.top_2000_position_of_the_playing_track
conditions:
  - condition: template
    value_template: "{{ 'person.anna' in trigger.to_state.attributes.voted_by | default([]) }}"
actions:
  - action: notify.notify
    data:
      title: "Your track is on!"
      message: >
        #{{ trigger.to_state.state }}:
        {{ trigger.to_state.attributes.artist }} - {{ trigger.to_state.attributes.title }}
```

Replace `person.anna` with the entity id of the person.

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

You choose in the settings (**Edition**) which edition you want to see:

- **This year** shows the newest edition. That is this year's list as soon as it is published, and last year's list until then.
- **Last year** always shows the list of the year before this one, also after this year's list is published.

Both follow the calendar by themselves. When a new year starts, "last year" moves on to the list that was "this year" before, and you do not have to change or update anything.

The integration looks for the edition by itself: it tries the wanted year, then the years before it (at most three), and it never goes back to an older edition than the one it already has. The chart is checked every hour, so after the publication the new list shows up within the hour.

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
