"""Weather platform for Microclimate."""

from __future__ import annotations

from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfPressure, UnitOfSpeed, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MicroclimateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Microclimate weather entity."""
    coordinator: MicroclimateCoordinator = entry.runtime_data
    async_add_entities([MicroclimateWeather(coordinator)])


class MicroclimateWeather(CoordinatorEntity[MicroclimateCoordinator], WeatherEntity):
    """Weather entity for the Microclimate ensemble forecast."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.METERS_PER_SECOND
    _attr_supported_features = (
        WeatherEntityFeature.FORECAST_DAILY | WeatherEntityFeature.FORECAST_HOURLY
    )

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        """Initialize the weather entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{coordinator.client.unique_id}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.client.unique_id)},
            "name": "Microclimate",
            "manufacturer": "Microclimate",
            "entry_type": "service",
        }

    @property
    def native_temperature(self) -> float | None:
        """Return the current temperature."""
        return self.coordinator.data.current.get("temperature")

    @property
    def humidity(self) -> float | None:
        """Return the current humidity."""
        return self.coordinator.data.current.get("humidity")

    @property
    def native_pressure(self) -> float | None:
        """Return the current pressure."""
        return self.coordinator.data.current.get("pressure")

    @property
    def native_wind_speed(self) -> float | None:
        """Return the current wind speed in m/s."""
        return self.coordinator.data.current.get("wind_speed")

    @property
    def wind_bearing(self) -> float | None:
        """Return the current wind bearing."""
        return self.coordinator.data.current.get("wind_direction")

    @property
    def condition(self) -> str | None:
        """Return the current condition."""
        return self.coordinator.data.current.get("condition")

    async def async_forecast_hourly(self) -> list[Forecast]:
        """Return hourly forecast."""
        forecasts: list[Forecast] = []
        for h in self.coordinator.data.hourly:
            wind_speed = h.get("wind_speed")
            forecasts.append(
                Forecast(
                    datetime=h["timestamp"],
                    native_temperature=h.get("temperature"),
                    native_apparent_temperature=h.get("feels_like"),
                    humidity=h.get("humidity"),
                    native_pressure=h.get("pressure"),
                    native_wind_speed=wind_speed,
                    wind_bearing=h.get("wind_direction"),
                    native_precipitation=h.get("precipitation_amount"),
                    precipitation_probability=h.get("precipitation_probability"),
                    condition=h.get("condition"),
                    cloud_coverage=h.get("cloud_cover"),
                    native_dew_point=h.get("dew_point"),
                )
            )
        return forecasts

    async def async_forecast_daily(self) -> list[Forecast]:
        """Return daily forecast."""
        forecasts: list[Forecast] = []
        for d in self.coordinator.data.daily:
            # HA requires RFC 3339 (full UTC datetime). A bare date like
            # "2026-04-06" causes wrong day-of-week labels in the weather card.
            date_str = d["date"] + "T12:00:00+00:00"
            forecasts.append(
                Forecast(
                    datetime=date_str,
                    native_temperature=d.get("temperature_max"),
                    native_templow=d.get("temperature_min"),
                    native_precipitation=d.get("precipitation_amount"),
                    precipitation_probability=d.get("precipitation_probability"),
                    condition=d.get("condition"),
                )
            )
        return forecasts
