from __future__ import annotations

from typing import TypeVar

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import DOMAIN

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
