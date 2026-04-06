"""Config flow for Microclimate."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .client import MicroclimateClient
from .const import CONF_API_URL, DEFAULT_NAME, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_URL, default="http://localhost:8099"): str,
    }
)


class MicroclimateConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Microclimate."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            api_url = user_input[CONF_API_URL].rstrip("/")

            # Check if already configured
            await self.async_set_unique_id(api_url)
            self._abort_if_unique_id_configured()

            # Validate connection
            client = MicroclimateClient(api_url)
            try:
                await client.validate()
            except Exception:
                _LOGGER.exception("Failed to connect to Microclimate API")
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=DEFAULT_NAME,
                    data={CONF_API_URL: api_url},
                )
            finally:
                await client.close()

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )
