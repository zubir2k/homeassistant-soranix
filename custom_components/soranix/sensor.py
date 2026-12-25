"""Sensor platform for Soranix."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import SoranixConfigEntry
from .const import DOMAIN, SERVICE_ICONS, SERVICE_NAMES
from .coordinator import SoranixCoordinator

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class SoranixSensorEntityDescription(SensorEntityDescription):
    """Describe a Soranix diagnostic sensor."""

    value_fn: Callable[[SoranixCoordinator], StateType]


def _format_service(coordinator: SoranixCoordinator) -> str | None:
    """Return a human-readable service name from Soranix status."""
    if not coordinator.data:
        return None
    svc = coordinator.data.get("service")
    if not isinstance(svc, str) or not svc:
        return None
    return SERVICE_NAMES.get(svc, svc)


SENSORS: tuple[SoranixSensorEntityDescription, ...] = (
    SoranixSensorEntityDescription(
        key="service",
        translation_key="service",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_format_service,
    ),
    SoranixSensorEntityDescription(
        key="version",
        translation_key="version",
        icon="mdi:tag-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda coordinator: (
            coordinator.data.get("version") if coordinator.data else None
        ),
    ),
    SoranixSensorEntityDescription(
        key="host",
        translation_key="host",
        icon="mdi:ip-network-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda coordinator: coordinator.client.host,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SoranixConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Soranix sensors from a config entry."""
    async_add_entities(
        SoranixSensor(entry.runtime_data, entry, description)
        for description in SENSORS
    )


class SoranixSensor(CoordinatorEntity[SoranixCoordinator], SensorEntity):
    """Diagnostic sensor for a Soranix instance."""

    entity_description: SoranixSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SoranixCoordinator,
        entry: SoranixConfigEntry,
        description: SoranixSensorEntityDescription,
    ) -> None:
        """Initialize the Soranix diagnostic sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Soranix ({coordinator.client.host})",
            manufacturer="Soranix",
            model="Desktop Player",
            sw_version=coordinator.data.get("version") if coordinator.data else None,
        )

    @property
    def icon(self) -> str | None:
        """Return a dynamic icon for the active service sensor."""
        if self.entity_description.key == "service":
            svc = (
                self.coordinator.data.get("service")
                if self.coordinator.data
                else None
            )
            return SERVICE_ICONS.get(str(svc), "mdi:music-box-multiple")
        return super().icon

    @property
    def native_value(self) -> StateType:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator)
