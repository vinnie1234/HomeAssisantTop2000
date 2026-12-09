from __future__ import annotations

from typing import TypeVar

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import DOMAIN
from .coordinator import Top2000NowPlayingCoordinator
from .models import Track
from .vote_book import VoteBook

_CoordinatorT = TypeVar("_CoordinatorT", bound=DataUpdateCoordinator)


class Top2000Entity(CoordinatorEntity[_CoordinatorT]):
    """What every Top 2000 entity shares: one device, and a name and unique id from its key."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: _CoordinatorT, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Top 2000",
            manufacturer="NPO Radio 2",
            entry_type=DeviceEntryType.SERVICE,
        )


class Top2000PlayingEntity(Top2000Entity[Top2000NowPlayingCoordinator]):
    """An entity about the track that is playing. It also says who voted for that track, so it follows the votes."""

    def __init__(
        self, coordinator: Top2000NowPlayingCoordinator, entry: ConfigEntry, key: str, votes: VoteBook
    ) -> None:
        super().__init__(coordinator, entry, key)
        self._votes = votes

    @property
    def _playing_track(self) -> Track | None:
        """The track in the Top 2000 that is playing; None when nothing plays or it is not in the chart."""
        current = self.coordinator.data.current
        return current.top2000_track if current else None

    @property
    def _voted_by(self) -> list[str]:
        """The entity ids of the persons who voted for the track that is playing."""
        track = self._playing_track
        return list(self._votes.voters_of(track)) if track else []

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._votes.async_add_listener(self.async_write_ha_state))
