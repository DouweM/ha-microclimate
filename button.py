"""Button platform for Microclimate actions."""

from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MicroclimateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Microclimate button entities."""
    coordinator: MicroclimateCoordinator = entry.runtime_data
    async_add_entities([
        MicroclimateCollectButton(coordinator),
        MicroclimateCalibrateButton(coordinator),
        MicroclimateCalibrateFullButton(coordinator),
        MicroclimateBackfillButton(coordinator),
    ])


class _MicroclimateButton(CoordinatorEntity[MicroclimateCoordinator], ButtonEntity):
    """Base class for Microclimate buttons."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: MicroclimateCoordinator, suffix: str) -> None:
        """Initialize the button."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{coordinator.client.unique_id}_{suffix}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.client.unique_id)},
        }


class MicroclimateCollectButton(_MicroclimateButton):
    """Trigger a data collection cycle."""

    _attr_name = "Collect Now"
    _attr_icon = "mdi:download"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "collect")

    async def async_press(self) -> None:
        """Trigger collection."""
        session = await self.coordinator.client._get_session()
        resp = await session.post(f"{self.coordinator.client.api_url}/api/collect")
        resp.raise_for_status()
        _LOGGER.info("Microclimate collection triggered")
        await self.coordinator.async_request_refresh()


class MicroclimateCalibrateButton(_MicroclimateButton):
    """Trigger recalibration (rolling bias tables + precip calibration)."""

    _attr_name = "Calibrate (Quick)"
    _attr_icon = "mdi:tune"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "calibrate")

    async def async_press(self) -> None:
        """Trigger calibration."""
        session = await self.coordinator.client._get_session()
        resp = await session.post(f"{self.coordinator.client.api_url}/api/calibrate")
        resp.raise_for_status()
        _LOGGER.info("Microclimate calibration triggered")
        await self.coordinator.async_request_refresh()


class MicroclimateCalibrateFullButton(_MicroclimateButton):
    """Trigger recalibration (same as quick; kept for compatibility with older setups)."""

    _attr_name = "Calibrate (Full)"
    _attr_icon = "mdi:cog-sync"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "calibrate_full")

    async def async_press(self) -> None:
        """Trigger calibration (the backend runs the same full calibration either way)."""
        session = await self.coordinator.client._get_session()
        resp = await session.post(
            f"{self.coordinator.client.api_url}/api/calibrate",
            params={"full": "true"},
        )
        resp.raise_for_status()
        _LOGGER.info("Microclimate calibration triggered")
        await self.coordinator.async_request_refresh()


class MicroclimateBackfillButton(_MicroclimateButton):
    """Trigger historical data backfill."""

    _attr_name = "Backfill"
    _attr_icon = "mdi:history"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "backfill")

    async def async_press(self) -> None:
        """Trigger backfill."""
        session = await self.coordinator.client._get_session()
        resp = await session.post(
            f"{self.coordinator.client.api_url}/api/backfill",
            params={"days": "365"},
        )
        resp.raise_for_status()
        _LOGGER.info("Microclimate backfill triggered")
        await self.coordinator.async_request_refresh()
