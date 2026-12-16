"""Config flow for Soranix integration."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    SoranixApiClient,
    SoranixAuthError,
    SoranixConnectionError,
    SoranixError,
    normalize_host,
)
from .const import DEFAULT_PORT, DOMAIN

_LOGGER = logging.getLogger(__name__)

TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=65535)
        ),
        vol.Required(CONF_TOKEN): TOKEN_SELECTOR,
    }
)


class SoranixConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Soranix."""

    VERSION = 1

    async def _async_validate(
        self, host: str, port: int, token: str
    ) -> dict[str, Any]:
        """Validate connection to Soranix Local API."""
        client = SoranixApiClient(
            session=async_get_clientsession(self.hass),
            host=host,
            port=port,
            token=token,
        )
        return await client.async_get_status()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = normalize_host(user_input[CONF_HOST])
            port = int(user_input[CONF_PORT])
            token = user_input[CONF_TOKEN].strip()

            await self.async_set_unique_id(f"{host.lower()}:{port}")
            self._abort_if_unique_id_configured()

            try:
                await self._async_validate(host, port, token)
            except SoranixAuthError:
                errors["base"] = "invalid_auth"
            except (SoranixConnectionError, SoranixError):
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception connecting to Soranix")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=f"Soranix ({host})",
                    data={CONF_HOST: host, CONF_PORT: port, CONF_TOKEN: token},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle re-authentication when the Soranix API token changes."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm new Bearer token for Soranix."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()
        host = reauth_entry.data[CONF_HOST]
        port = reauth_entry.data.get(CONF_PORT, DEFAULT_PORT)

        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            try:
                await self._async_validate(host, port, token)
            except SoranixAuthError:
                errors["base"] = "invalid_auth"
            except (SoranixConnectionError, SoranixError):
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception re-authenticating Soranix")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    reauth_entry,
                    data_updates={CONF_TOKEN: token},
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): TOKEN_SELECTOR}),
            description_placeholders={"host": host},
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Allow updating Soranix host, port, or Bearer token without recreating."""
        errors: dict[str, str] = {}
        reconfigure_entry = self._get_reconfigure_entry()

        if user_input is not None:
            host = normalize_host(user_input[CONF_HOST])
            port = int(user_input[CONF_PORT])
            new_token = user_input.get(CONF_TOKEN, "").strip()
            token = new_token or reconfigure_entry.data[CONF_TOKEN]
            new_uid = f"{host.lower()}:{port}"

            if new_uid != reconfigure_entry.unique_id:
                await self.async_set_unique_id(new_uid)
                self._abort_if_unique_id_configured()

            try:
                await self._async_validate(host, port, token)
            except SoranixAuthError:
                errors["base"] = "invalid_auth"
            except (SoranixConnectionError, SoranixError):
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception reconfiguring Soranix")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    reconfigure_entry,
                    unique_id=new_uid,
                    title=f"Soranix ({host})",
                    data_updates={CONF_HOST: host, CONF_PORT: port, CONF_TOKEN: token},
                )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_HOST, default=reconfigure_entry.data[CONF_HOST]
                ): str,
                vol.Required(
                    CONF_PORT,
                    default=reconfigure_entry.data.get(CONF_PORT, DEFAULT_PORT),
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
                vol.Optional(CONF_TOKEN): TOKEN_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=schema,
            errors=errors,
        )
