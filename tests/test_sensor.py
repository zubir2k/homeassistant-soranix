"""Tests for the Soranix diagnostic sensors."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from tests.conftest import SAMPLE_STATUS, TEST_HOST

SOURCE_ENTITY_ID = "sensor.soranix_192_0_2_10_source"
VERSION_ENTITY_ID = "sensor.soranix_192_0_2_10_version"
HOST_ENTITY_ID = "sensor.soranix_192_0_2_10_host"


async def test_diagnostic_sensors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
    mock_soranix_client: MagicMock,
) -> None:
    """Test Source is enabled by default while Version and Host are disabled."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    source_state = hass.states.get(SOURCE_ENTITY_ID)
    assert source_state is not None
    assert source_state.state == "Spotify"
    assert source_state.attributes["icon"] == "mdi:spotify"

    # Switching service maps short codes to human-readable names and icons
    coordinator = mock_config_entry.runtime_data
    for code, expected, expected_icon in (
        ("ytm", "YouTube Music", "mdi:youtube"),
        ("px", "Plex", "mdi:plex"),
        ("rb", "Radio", "mdi:radio"),
    ):
        mock_soranix_client.async_get_status.return_value = {
            **SAMPLE_STATUS,
            "service": code,
        }
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        state = hass.states.get(SOURCE_ENTITY_ID)
        assert state.state == expected
        assert state.attributes["icon"] == expected_icon

    # Version and Host are disabled by default
    assert hass.states.get(VERSION_ENTITY_ID) is None
    assert hass.states.get(HOST_ENTITY_ID) is None

    version_entry = entity_registry.async_get(VERSION_ENTITY_ID)
    host_entry = entity_registry.async_get(HOST_ENTITY_ID)
    assert version_entry is not None
    assert version_entry.disabled_by == er.RegistryEntryDisabler.INTEGRATION
    assert host_entry is not None
    assert host_entry.disabled_by == er.RegistryEntryDisabler.INTEGRATION

    # Enable Version and Host and reload to verify values
    entity_registry.async_update_entity(VERSION_ENTITY_ID, disabled_by=None)
    entity_registry.async_update_entity(HOST_ENTITY_ID, disabled_by=None)
    await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get(VERSION_ENTITY_ID).state == SAMPLE_STATUS["version"]
    assert hass.states.get(HOST_ENTITY_ID).state == TEST_HOST
