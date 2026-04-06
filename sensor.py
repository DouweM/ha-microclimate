"""Sensor platform for Microclimate diagnostics."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MicroclimateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Microclimate diagnostic sensors."""
    coordinator: MicroclimateCoordinator = entry.runtime_data
    async_add_entities([
        MicroclimateMAESensor(coordinator),
        MicroclimateSourcesSensor(coordinator),
    ])


class MicroclimateMAESensor(CoordinatorEntity[MicroclimateCoordinator], SensorEntity):
    """Sensor showing the ensemble's current MAE (accuracy)."""

    _attr_has_entity_name = True
    _attr_name = "Forecast MAE"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:target"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{coordinator.client.unique_id}_mae"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.client.unique_id)},
        }

    @property
    def native_value(self) -> float | None:
        """Return the current MAE."""
        accuracy = self.coordinator.data.accuracy
        if accuracy and "mae" in accuracy:
            return accuracy["mae"]
        return None


class MicroclimateSourcesSensor(CoordinatorEntity[MicroclimateCoordinator], SensorEntity):
    """Sensor showing the number of active forecast sources."""

    _attr_has_entity_name = True
    _attr_name = "Active Sources"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:weather-cloudy-arrow-right"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{coordinator.client.unique_id}_sources"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.client.unique_id)},
        }

    @property
    def native_value(self) -> int | None:
        """Return the number of loaded regression models."""
        status = self.coordinator.data.status
        if status and "regression_loaded" in status:
            return len(status["regression_loaded"])
        return None
