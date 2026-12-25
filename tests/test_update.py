"""Tests for the Soranix update platform."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.soranix.api import SoranixConnectionError
from tests.conftest import SAMPLE_STATUS

UPDATE_ENTITY_ID = "update.soranix_192_0_2_10"


async def test_update_entity_detects_new_release(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_soranix_client: MagicMock,
    mock_github_release: AsyncMock,
) -> None:
    """Test update entity turns on when a newer GitHub release is available."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get(UPDATE_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes["installed_version"] == "1.0.350"
    assert state.attributes["latest_version"] == "1.0.351"
    assert (
        state.attributes["release_url"]
        == "https://github.com/mixooo/Soranix/releases/tag/v1.0.351"
    )
    assert state.attributes["release_summary"] == "Soranix 1.0.351 release notes"

    # Cached installed_version stays available if Soranix closes temporarily
    mock_soranix_client.async_get_status.side_effect = SoranixConnectionError("offline")
    coordinator = mock_config_entry.runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    state = hass.states.get(UPDATE_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes["installed_version"] == "1.0.350"

    # Updating Soranix to 1.0.351 clears the update notification
    mock_soranix_client.async_get_status.side_effect = None
    mock_soranix_client.async_get_status.return_value = {
        **SAMPLE_STATUS,
        "version": "1.0.351",
    }
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    state = hass.states.get(UPDATE_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert state.attributes["installed_version"] == "1.0.351"
    assert state.attributes["latest_version"] == "1.0.351"
