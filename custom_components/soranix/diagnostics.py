"""Diagnostics support for Soranix (credentials and host details redacted)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST, CONF_TOKEN
from homeassistant.core import HomeAssistant

from . import SoranixConfigEntry

TO_REDACT = {CONF_TOKEN, CONF_HOST, "token", "host", "authorization"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SoranixConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a Soranix config entry with secrets redacted."""
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(
            {
                "entry_id": entry.entry_id,
                "data": dict(entry.data),
                "options": dict(entry.options),
            },
            TO_REDACT,
        ),
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "status": async_redact_data(coordinator.data or {}, TO_REDACT),
        },
    }
