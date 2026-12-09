"""What Radio 2 plays now, as a read-only media player: cover, title, artist and a progress bar."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.media_player import MediaPlayerEntity, MediaPlayerState, MediaType
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import Top2000NowPlayingCoordinator
from .entity import Top2000PlayingEntity
from .models import PlayedTrack
from .vote_book import VoteBook


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime = entry.runtime_data
    async_add_entities([Top2000NowPlayingPlayer(runtime.now_playing, entry, runtime.votes)])


class Top2000NowPlayingPlayer(Top2000PlayingEntity, MediaPlayerEntity):
    """Playing while a track plays, idle in between (news, a presenter). It has no controls."""

    _attr_media_content_type = MediaType.MUSIC
    _attr_media_image_remotely_accessible = True

    def __init__(self, coordinator: Top2000NowPlayingCoordinator, entry: ConfigEntry, votes: VoteBook) -> None:
        super().__init__(coordinator, entry, "now_playing", votes)

    @property
    def _current(self) -> PlayedTrack | None:
        return self.coordinator.data.current

    @property
    def state(self) -> MediaPlayerState:
        return MediaPlayerState.PLAYING if self._current else MediaPlayerState.IDLE

    @property
    def media_title(self) -> str | None:
        current = self._current
        return current.title if current else None

    @property
    def media_artist(self) -> str | None:
        current = self._current
        return current.artist if current else None

    @property
    def media_image_url(self) -> str | None:
        current = self._current
        return current.image_url if current else None

    @property
    def media_duration(self) -> int | None:
        current = self._current
        return int((current.ended - current.started).total_seconds()) if current else None

    @property
    def media_position(self) -> int | None:
        current = self._current
        return int((self.coordinator.data.updated - current.started).total_seconds()) if current else None

    @property
    def media_position_updated_at(self) -> datetime | None:
        return self.coordinator.data.updated if self._current else None

    @property
    def extra_state_attributes(self) -> dict:
        current = self._current
        top2000_track = self._playing_track
        return {
            "top2000_position": top2000_track.position if top2000_track else None,
            "voted_by": self._voted_by,
            "spotify_url": current.spotify_url if current else None,
        }
