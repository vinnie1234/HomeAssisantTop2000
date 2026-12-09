from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import Top2000ChartCoordinator, Top2000NowPlayingCoordinator
from .entity import Top2000Entity, Top2000PlayingEntity
from .vote_book import VoteBook


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime = entry.runtime_data
    async_add_entities(
        [
            Top2000PositionSensor(runtime.now_playing, entry, runtime.votes),
            Top2000EditionSensor(runtime.chart, entry),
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
            "excel_url": edition.excel_url,
            "pdf_url": edition.pdf_url,
        }
