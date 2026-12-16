"""Tests for Soranix media_player entity and actions."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.components.media_player import (
    MediaPlayerState,
    RepeatMode,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.soranix.api import SoranixAuthError, SoranixConnectionError
from custom_components.soranix.const import DOMAIN

from .conftest import SAMPLE_STATUS


async def _setup_player(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> str:
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id(
        MEDIA_PLAYER_DOMAIN, DOMAIN, f"{mock_config_entry.entry_id}_player"
    )
    assert entity_id is not None
    return entity_id


async def test_media_player_state_and_attributes(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_soranix_client: MagicMock,
) -> None:
    """Test playback states, metadata, and coordinator availability."""
    entity_id = await _setup_player(hass, mock_config_entry)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == MediaPlayerState.PLAYING
    assert state.attributes["media_title"] == "Midnight City"
    assert state.attributes["media_artist"] == "M83, Guest"
    assert state.attributes["media_album_name"] == "Hurry Up, We're Dreaming"
    assert state.attributes["volume_level"] == pytest.approx(0.65)
    assert state.attributes["media_duration"] == 210
    assert state.attributes["media_position"] == 42
    assert state.attributes["shuffle"] is True
    assert state.attributes["repeat"] == RepeatMode.ALL
    assert state.attributes["source"] == "spotify"
    assert state.attributes["service"] == "spotify"

    # Paused -> Idle -> Off -> Unavailable
    coordinator = mock_config_entry.runtime_data
    for payload, expected in (
        ({**SAMPLE_STATUS, "state": "paused"}, MediaPlayerState.PAUSED),
        ({**SAMPLE_STATUS, "state": "idle", "track": {}}, MediaPlayerState.IDLE),
        ({"ready": False}, MediaPlayerState.OFF),
    ):
        mock_soranix_client.async_get_status.return_value = payload
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get(entity_id).state == expected

    mock_soranix_client.async_get_status.side_effect = SoranixConnectionError("offline")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == STATE_UNAVAILABLE


async def test_media_player_commands_and_error_translation(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_soranix_client: MagicMock,
) -> None:
    """Test transport/control services and HomeAssistantError translation."""
    entity_id = await _setup_player(hass, mock_config_entry)

    for svc, expected_cmd in (
        ("media_play", "play"),
        ("media_pause", "pause"),
        ("media_stop", "stop"),
        ("media_next_track", "next"),
        ("media_previous_track", "prev"),
    ):
        await hass.services.async_call(
            MEDIA_PLAYER_DOMAIN, svc, {ATTR_ENTITY_ID: entity_id}, blocking=True
        )
        mock_soranix_client.async_command.assert_awaited_with(expected_cmd)

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        "volume_set",
        {ATTR_ENTITY_ID: entity_id, "volume_level": 0.42},
        blocking=True,
    )
    mock_soranix_client.async_set_volume.assert_awaited_with(42)

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        "media_seek",
        {ATTR_ENTITY_ID: entity_id, "seek_position": 30},
        blocking=True,
    )
    mock_soranix_client.async_seek.assert_awaited_with(30_000)

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        "shuffle_set",
        {ATTR_ENTITY_ID: entity_id, "shuffle": False},
        blocking=True,
    )
    mock_soranix_client.async_set_shuffle.assert_awaited_with(False)

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        "repeat_set",
        {ATTR_ENTITY_ID: entity_id, "repeat": RepeatMode.ONE},
        blocking=True,
    )
    mock_soranix_client.async_set_repeat.assert_awaited_with("one")

    # Connection error raises HomeAssistantError
    mock_soranix_client.async_command.side_effect = SoranixConnectionError("down")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            MEDIA_PLAYER_DOMAIN,
            "media_play",
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )

    # Auth error triggers reauth and raises HomeAssistantError
    mock_soranix_client.async_command.side_effect = SoranixAuthError("401")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            MEDIA_PLAYER_DOMAIN,
            "media_play",
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )
    await hass.async_block_till_done()
    assert len(hass.config_entries.flow.async_progress_by_handler(DOMAIN)) == 1
