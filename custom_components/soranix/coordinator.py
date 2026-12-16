"""DataUpdateCoordinator for the Soranix integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    SoranixApiClient,
    SoranixAuthError,
    SoranixConnectionError,
    SoranixError,
)
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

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
