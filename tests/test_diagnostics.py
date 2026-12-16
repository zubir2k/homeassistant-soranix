"""Tests for Soranix diagnostics."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.components.diagnostics import REDACTED
from homeassistant.const import CONF_HOST, CONF_TOKEN
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.soranix.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import TEST_HOST, TEST_TOKEN


async def test_diagnostics_redacts_secrets(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_soranix_client: MagicMock,
) -> None:
    """Test diagnostics redacts Bearer token and host details."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert diag["entry"]["data"][CONF_TOKEN] == REDACTED
    assert diag["entry"]["data"][CONF_HOST] == REDACTED
    assert diag["coordinator"]["last_update_success"] is True
    assert diag["coordinator"]["status"]["state"] == "playing"

    serialized = str(diag)
    assert TEST_TOKEN not in serialized
    assert TEST_HOST not in serialized
