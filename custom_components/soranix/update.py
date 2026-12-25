"""Update platform for Soranix."""

from __future__ import annotations

from homeassistant.components.update import UpdateEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import SoranixConfigEntry
from .const import DOMAIN
from .coordinator import SoranixCoordinator, SoranixReleaseCoordinator

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SoranixConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Soranix update entity from a config entry."""
    release_coordinator: SoranixReleaseCoordinator = hass.data[DOMAIN][
        "release_coordinator"
    ]
    async_add_entities(
        [SoranixUpdateEntity(entry.runtime_data, release_coordinator, entry)]
    )


class SoranixUpdateEntity(CoordinatorEntity[SoranixCoordinator], UpdateEntity):
    """Update entity tracking Soranix desktop releases."""

    _attr_has_entity_name = True
    _attr_title = "Soranix"

    def __init__(
        self,
        coordinator: SoranixCoordinator,
        release_coordinator: SoranixReleaseCoordinator,
        entry: SoranixConfigEntry,
    ) -> None:
        """Initialize the Soranix update entity."""
        super().__init__(coordinator)
        self._release_coordinator = release_coordinator
        self._attr_unique_id = f"{entry.entry_id}_update"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Soranix ({coordinator.client.host})",
            manufacturer="Soranix",
            model="Desktop Player",
            sw_version=coordinator.data.get("version") if coordinator.data else None,
        )
        self._last_installed_version: str | None = (
            coordinator.data.get("version") if coordinator.data else None
        )

    async def async_added_to_hass(self) -> None:
        """Register release coordinator listener."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._release_coordinator.async_add_listener(self._handle_release_update)
        )

    @callback
    def _handle_release_update(self) -> None:
        """Update entity state when GitHub release data refreshes."""
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Stay available once an installed version has been seen."""
        return self.installed_version is not None

    @property
    def installed_version(self) -> str | None:
        """Return the running Soranix version reported by Local API."""
        if self.coordinator.data:
            ver = self.coordinator.data.get("version")
            if isinstance(ver, str) and ver:
                self._last_installed_version = ver
                return ver
        return self._last_installed_version

    @property
    def latest_version(self) -> str | None:
        """Return the latest stable Soranix release version."""
        if self._release_coordinator.data:
            return self._release_coordinator.data.get("version")
        return None

    @property
    def release_url(self) -> str | None:
        """Return the GitHub release URL."""
        if self._release_coordinator.data:
            return self._release_coordinator.data.get("url")
        return None

    @property
    def release_summary(self) -> str | None:
        """Return release notes summary."""
        if self._release_coordinator.data:
            return self._release_coordinator.data.get("summary")
        return None
