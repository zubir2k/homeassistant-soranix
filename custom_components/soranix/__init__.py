"""The Soranix integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SoranixApiClient
from .const import DEFAULT_PORT, DOMAIN, VERSION
from .coordinator import SoranixCoordinator, SoranixReleaseCoordinator

FRONTEND_URL_BASE = "/soranix_files"
FRONTEND_DIR = Path(__file__).parent / "frontend"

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

    if not domain_data.get("frontend_registered") and getattr(hass, "http", None):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(FRONTEND_URL_BASE, str(FRONTEND_DIR), False)]
        )
        if "frontend_extra_module_url" in hass.data:
            add_extra_js_url(hass, f"{FRONTEND_URL_BASE}/soranix-card.js?v={VERSION}")
        domain_data["frontend_registered"] = True

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SoranixConfigEntry) -> bool:
    """Unload a Soranix config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded and not hass.config_entries.async_loaded_entries(DOMAIN):
        hass.data.pop(DOMAIN, None)
    return unloaded
