"""DataUpdateCoordinator for the Soranix integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import TYPE_CHECKING, Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    SoranixApiClient,
    SoranixAuthError,
    SoranixConnectionError,
    SoranixError,
)
from .const import (
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    GITHUB_LATEST_RELEASE_URL,
    REQUEST_TIMEOUT,
    UPDATE_CHECK_INTERVAL_HOURS,
)

if TYPE_CHECKING:
    from . import SoranixConfigEntry

_LOGGER = logging.getLogger(__name__)


class SoranixCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator that polls Soranix playback status."""

    config_entry: SoranixConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: SoranixConfigEntry,
        client: SoranixApiClient,
    ) -> None:
        """Initialize the Soranix coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch latest status from Soranix."""
        try:
            return await self.client.async_get_status()
        except SoranixAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except (SoranixConnectionError, SoranixError) as err:
            raise UpdateFailed(str(err)) from err


class SoranixReleaseCoordinator(DataUpdateCoordinator[dict[str, Any] | None]):
    """Coordinator that periodically checks GitHub for the latest Soranix release."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the GitHub release coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_release",
            update_interval=timedelta(hours=UPDATE_CHECK_INTERVAL_HOURS),
        )
        self._session = async_get_clientsession(hass)

    async def _async_update_data(self) -> dict[str, Any] | None:
        """Fetch latest stable Soranix release metadata from GitHub."""
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "homeassistant-soranix",
        }
        try:
            async with self._session.get(
                GITHUB_LATEST_RELEASE_URL,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                if resp.status != 200:
                    _LOGGER.debug(
                        "GitHub release check returned HTTP %s", resp.status
                    )
                    return self.data
                payload = await resp.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            _LOGGER.debug("GitHub release check failed: %s", err)
            return self.data

        tag = str(payload.get("tag_name") or "").lstrip("v").strip()
        if not tag:
            return self.data
        body = str(payload.get("body") or "").strip()
        return {
            "version": tag,
            "url": payload.get("html_url"),
            "summary": body[:500] if body else None,
        }
