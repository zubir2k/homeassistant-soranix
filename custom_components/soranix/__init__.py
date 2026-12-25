"""The Soranix integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SoranixApiClient
from .const import DEFAULT_PORT, DOMAIN
from .coordinator import SoranixCoordinator, SoranixReleaseCoordinator

PLATFORMS: list[Platform] = [
    Platform.MEDIA_PLAYER,
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
    Platform.UPDATE,
]

type SoranixConfigEntry = ConfigEntry[SoranixCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: SoranixConfigEntry) -> bool:
    """Set up Soranix from a config entry."""
    client = SoranixApiClient(
        session=async_get_clientsession(hass),
        host=entry.data[CONF_HOST],
        port=entry.data.get(CONF_PORT, DEFAULT_PORT),
        token=entry.data[CONF_TOKEN],
    )
    coordinator = SoranixCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    domain_data = hass.data.setdefault(DOMAIN, {})
    release_coordinator: SoranixReleaseCoordinator | None = domain_data.get(
        "release_coordinator"
    )
    if release_coordinator is None:
        release_coordinator = SoranixReleaseCoordinator(hass)
        domain_data["release_coordinator"] = release_coordinator
        await release_coordinator.async_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SoranixConfigEntry) -> bool:
    """Unload a Soranix config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded and not hass.config_entries.async_loaded_entries(DOMAIN):
        hass.data.pop(DOMAIN, None)
    return unloaded
