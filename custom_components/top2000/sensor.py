from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import Top2000ChartCoordinator, Top2000NowPlayingCoordinator
from .entity import Top2000Entity, Top2000PlayingEntity
from .payload import dropped_out_tracks_payload, voted_tracks_payload
from .vote_book import VoteBook


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime = entry.runtime_data
    async_add_entities(
        [
            Top2000PositionSensor(runtime.now_playing, entry, runtime.votes),
            Top2000EditionSensor(runtime.chart, entry),
            Top2000VotesSensor(runtime.chart, entry, runtime.votes),
            Top2000DroppedOutSensor(runtime.chart, entry),
        ]
    )


class Top2000PositionSensor(Top2000PlayingEntity, SensorEntity):
    """The position of the track that is playing; unknown when it is not in the Top 2000 or nothing plays."""

    _attr_icon = "mdi:podium"

    def __init__(self, coordinator: Top2000NowPlayingCoordinator, entry: ConfigEntry, votes: VoteBook) -> None:
        super().__init__(coordinator, entry, "now_playing_position", votes)

    @property
    def native_value(self) -> int | None:
        track = self._playing_track
        return track.position if track else None

    @property
    def extra_state_attributes(self) -> dict:
        track = self._playing_track
        if track is None:
            return {}
        return {
            "artist": track.artist,
            "title": track.title,
            "previous_position": track.previous_position,
            "change": track.change,
            "movement": track.movement,
            "voted_by": self._voted_by,
        }


class Top2000EditionSensor(Top2000Entity[Top2000ChartCoordinator], SensorEntity):
    """The year of the edition that is loaded. The newest published edition is picked up by itself."""

    _attr_icon = "mdi:playlist-music"

    def __init__(self, coordinator: Top2000ChartCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "edition")

    @property
    def native_value(self) -> str:
        # Text, so the year is not shown as a number with a thousands separator
        return str(self.coordinator.data.year)

    @property
    def extra_state_attributes(self) -> dict:
        edition = self.coordinator.data
        return {
            "active": edition.active,
            "tracks": len(edition.tracks),
            "starts_at": edition.starts_at.isoformat() if edition.starts_at else None,
            "ends_at": edition.ends_at.isoformat() if edition.ends_at else None,
            "excel_url": edition.excel_url,
            "pdf_url": edition.pdf_url,
        }


class Top2000DroppedOutSensor(Top2000Entity[Top2000ChartCoordinator], SensorEntity):
    """How many tracks of the previous edition are not in the edition on show. Unknown when the previous edition is not
    available. The attribute `tracks` has those tracks and how they did in the previous edition."""

    _attr_icon = "mdi:playlist-remove"
    # A list of a hundred tracks or more is a lot for the database, and it is only ever read from the current state
    _unrecorded_attributes = frozenset({"tracks"})

    def __init__(self, coordinator: Top2000ChartCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "dropped_out")

    @property
    def native_value(self) -> int | None:
        dropped_out = self.coordinator.dropped_out
        return len(dropped_out.tracks) if dropped_out else None

    @property
    def extra_state_attributes(self) -> dict:
        dropped_out = self.coordinator.dropped_out
        if dropped_out is None:
            return {"year": self.coordinator.data.year}
        return {
            "year": self.coordinator.data.year,
            "previous_year": dropped_out.year,
            "tracks": dropped_out_tracks_payload(dropped_out),
        }


class Top2000VotesSensor(Top2000Entity[Top2000ChartCoordinator], SensorEntity):
    """How many votes there are for the edition on show. The attribute `persons` has the tracks of each person."""

    _attr_icon = "mdi:thumb-up-outline"
    # The tracks of every person are written again with each vote; they are only ever read from the current state
    _unrecorded_attributes = frozenset({"persons"})

    def __init__(self, coordinator: Top2000ChartCoordinator, entry: ConfigEntry, votes: VoteBook) -> None:
        super().__init__(coordinator, entry, "votes")
        self._votes = votes

    @property
    def native_value(self) -> int:
        return sum(len(tracks) for tracks in self._votes.tracks().values())

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "year": self.coordinator.data.year,
            "persons": voted_tracks_payload(self._votes.tracks()),
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._votes.async_add_listener(self.async_write_ha_state))
