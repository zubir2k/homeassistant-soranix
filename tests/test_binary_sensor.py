"""Tests for the Soranix connectivity binary sensor."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.soranix.api import SoranixConnectionError

BINARY_SENSOR_ENTITY_ID = "binary_sensor.soranix_192_0_2_10_connectivity"
MEDIA_PLAYER_ENTITY_ID = "media_player.soranix_192_0_2_10"


async def test_connectivity_binary_sensor_tracks_player_state(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_soranix_client: MagicMock,
) -> None:
    """Test binary sensor stays available and flips to off when Soranix closes."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get(BINARY_SENSOR_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert hass.states.get(MEDIA_PLAYER_ENTITY_ID).state == "playing"

    # Simulate Soranix closing/exiting
    mock_soranix_client.async_get_status.side_effect = SoranixConnectionError(
        "connection refused"
    )
    coordinator = mock_config_entry.runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    state = hass.states.get(BINARY_SENSOR_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert hass.states.get(MEDIA_PLAYER_ENTITY_ID).state == STATE_UNAVAILABLE

    # Simulate Soranix reopening
    mock_soranix_client.async_get_status.side_effect = None
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    state = hass.states.get(BINARY_SENSOR_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
