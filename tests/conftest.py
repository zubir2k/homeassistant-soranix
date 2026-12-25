"""Fixtures for Soranix integration tests."""

from __future__ import annotations

import contextlib

with contextlib.suppress(ImportError, RuntimeError, OSError):
    import pycares

    if hasattr(pycares, "_shutdown_manager"):
        pycares._shutdown_manager.start()
    else:
        pycares.Channel()

with contextlib.suppress(ImportError, AttributeError):
    import habluetooth.util as _hbt_util

    if not hasattr(_hbt_util, "recover_adapter"):
        _hbt_util.recover_adapter = lambda *_args, **_kwargs: None

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.soranix.const import DEFAULT_PORT, DOMAIN

TEST_HOST = "192.0.2.10"
TEST_PORT = DEFAULT_PORT
TEST_TOKEN = "super-secret-soranix-token-256bit"

SAMPLE_STATUS: dict[str, Any] = {
    "ready": True,
    "state": "playing",
    "version": "1.0.350",
    "service": "spotify",
    "volume": 65,
    "position_ms": 42_000,
    "duration_ms": 210_000,
    "shuffle": True,
    "repeat": "all",
    "track": {
        "title": "Midnight City",
        "artists": ["M83", "Guest"],
        "album": "Hurry Up, We're Dreaming",
        "cover": "https://example.com/cover.jpg",
        "uri": "spotify:track:1eyzqe2QqGZUmfcPZtrIyt",
    },
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations in all tests."""


@pytest.fixture(autouse=True)
def mock_github_release() -> Generator[AsyncMock]:
    """Prevent real GitHub API requests during tests."""
    with patch(
        "custom_components.soranix.coordinator.SoranixReleaseCoordinator._async_update_data",
        new_callable=AsyncMock,
        return_value={
            "version": "1.0.351",
            "url": "https://github.com/mixooo/Soranix/releases/tag/v1.0.351",
            "summary": "Soranix 1.0.351 release notes",
        },
    ) as mock_release:
        yield mock_release


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a mock Soranix config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"Soranix ({TEST_HOST})",
        unique_id=f"{TEST_HOST}:{TEST_PORT}",
        data={
            CONF_HOST: TEST_HOST,
            CONF_PORT: TEST_PORT,
            CONF_TOKEN: TEST_TOKEN,
        },
        entry_id="test_soranix_entry",
    )


@pytest.fixture
def mock_soranix_client() -> Generator[MagicMock]:
    """Mock SoranixApiClient across __init__ and config_flow."""
    client = MagicMock()
    client.host = TEST_HOST
    client.port = TEST_PORT
    client.async_get_status = AsyncMock(return_value=dict(SAMPLE_STATUS))
    client.async_command = AsyncMock(return_value={"ok": True})
    client.async_set_volume = AsyncMock(return_value={"ok": True})
    client.async_seek = AsyncMock(return_value={"ok": True})
    client.async_set_shuffle = AsyncMock(return_value={"ok": True})
    client.async_set_repeat = AsyncMock(return_value={"ok": True})

    with (
        patch(
            "custom_components.soranix.SoranixApiClient",
            return_value=client,
        ),
        patch(
            "custom_components.soranix.config_flow.SoranixApiClient",
            return_value=client,
        ),
    ):
        yield client
