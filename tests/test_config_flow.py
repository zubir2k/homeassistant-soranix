"""Tests for Soranix config, reauth, and reconfigure flows."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.soranix.api import (
    SoranixAuthError,
    SoranixConnectionError,
    SoranixError,
)
from custom_components.soranix.const import DOMAIN

from .conftest import TEST_HOST, TEST_PORT, TEST_TOKEN


async def test_user_flow_success_and_duplicate_abort(
    hass: HomeAssistant, mock_soranix_client: MagicMock
) -> None:
    """Test successful user flow (with host normalization) and duplicate abort."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_HOST: f"http://{TEST_HOST}/",
            CONF_PORT: TEST_PORT,
            CONF_TOKEN: f"  {TEST_TOKEN}  ",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"Soranix ({TEST_HOST})"
    assert result["data"] == {
        CONF_HOST: TEST_HOST,
        CONF_PORT: TEST_PORT,
        CONF_TOKEN: TEST_TOKEN,
    }
    await hass.async_block_till_done()

    # Duplicate host:port aborts cleanly
    dup = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    dup = await hass.config_entries.flow.async_configure(
        dup["flow_id"],
        {CONF_HOST: TEST_HOST, CONF_PORT: TEST_PORT, CONF_TOKEN: TEST_TOKEN},
    )
    assert dup["type"] is FlowResultType.ABORT
    assert dup["reason"] == "already_configured"


async def test_user_flow_errors_and_recovery(
    hass: HomeAssistant, mock_soranix_client: MagicMock
) -> None:
    """Test invalid_auth, cannot_connect, and unknown errors recover cleanly."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    for exc, expected_err in (
        (SoranixAuthError("bad token"), "invalid_auth"),
        (SoranixConnectionError("refused"), "cannot_connect"),
        (SoranixError("HTTP 500"), "cannot_connect"),
        (RuntimeError("boom"), "unknown"),
    ):
        mock_soranix_client.async_get_status.side_effect = exc
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: TEST_HOST, CONF_PORT: TEST_PORT, CONF_TOKEN: TEST_TOKEN},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": expected_err}

    mock_soranix_client.async_get_status.side_effect = None
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: TEST_HOST, CONF_PORT: TEST_PORT, CONF_TOKEN: TEST_TOKEN},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_reauth_flow(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_soranix_client: MagicMock,
) -> None:
    """Test re-authentication flow updates token and reloads entry."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    mock_config_entry.async_start_reauth(hass)
    await hass.async_block_till_done()

    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert len(flows) == 1
    flow_id = flows[0]["flow_id"]

    # Invalid token shows error
    mock_soranix_client.async_get_status.side_effect = SoranixAuthError("401")
    result = await hass.config_entries.flow.async_configure(
        flow_id, {CONF_TOKEN: "wrong-token"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}

    # Valid new token succeeds and updates config entry
    mock_soranix_client.async_get_status.side_effect = None
    result = await hass.config_entries.flow.async_configure(
        flow_id, {CONF_TOKEN: "new-valid-token"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_config_entry.data[CONF_TOKEN] == "new-valid-token"


async def test_reconfigure_flow(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_soranix_client: MagicMock,
) -> None:
    """Test reconfigure updates host/port while preserving token if omitted."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": config_entries.SOURCE_RECONFIGURE,
            "entry_id": mock_config_entry.entry_id,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "192.0.2.20", CONF_PORT: 8890},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data[CONF_HOST] == "192.0.2.20"
    assert mock_config_entry.data[CONF_PORT] == 8890
    assert mock_config_entry.data[CONF_TOKEN] == TEST_TOKEN
    assert mock_config_entry.unique_id == "192.0.2.20:8890"
