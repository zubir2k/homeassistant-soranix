"""Binary sensor platform for Soranix."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import SoranixConfigEntry
from .const import DOMAIN
from .coordinator import SoranixCoordinator

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SoranixConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Soranix binary sensors from a config entry."""
    async_add_entities([SoranixConnectivityBinarySensor(entry.runtime_data, entry)])


class SoranixConnectivityBinarySensor(
    CoordinatorEntity[SoranixCoordinator], BinarySensorEntity
):
    """Binary sensor indicating whether Soranix desktop player is reachable."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: SoranixCoordinator, entry: SoranixConfigEntry
    ) -> None:
        """Initialize the Soranix connectivity binary sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_connectivity"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Soranix ({coordinator.client.host})",
            manufacturer="Soranix",
            model="Desktop Player",
            sw_version=coordinator.data.get("version") if coordinator.data else None,
        )

    @property
    def available(self) -> bool:
        """Keep the connectivity sensor available so it reports off when Soranix closes."""
        return True

    @property
    def is_on(self) -> bool:
        """Return True when the Soranix Local API is reachable."""
        return self.coordinator.last_update_success
