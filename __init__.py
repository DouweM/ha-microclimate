"""The Microclimate integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .client import MicroclimateClient
from .const import CONF_API_URL, DOMAIN
from .coordinator import MicroclimateCoordinator

PLATFORMS = [Platform.WEATHER, Platform.SENSOR, Platform.BUTTON]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Microclimate from a config entry."""
    client = MicroclimateClient(entry.data[CONF_API_URL])
    coordinator = MicroclimateCoordinator(hass, entry, client)

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: MicroclimateCoordinator = entry.runtime_data
        await coordinator.client.close()
    return unload_ok
