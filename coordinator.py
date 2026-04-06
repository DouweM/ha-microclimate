"""Data update coordinator for Microclimate."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import MicroclimateClient, MicroclimateData
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class MicroclimateCoordinator(DataUpdateCoordinator[MicroclimateData]):
    """Coordinator that fetches data from the Microclimate API."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: MicroclimateClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
            always_update=False,
        )
        self.config_entry = config_entry
        self.client = client

    async def _async_update_data(self) -> MicroclimateData:
        """Fetch data from the Microclimate API."""
        try:
            return await self.client.fetch_data()
        except Exception as err:
            raise UpdateFailed(f"Error fetching Microclimate data: {err}") from err
