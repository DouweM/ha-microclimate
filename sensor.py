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
    entities: list[SensorEntity] = [
        MicroclimateMAESensor(coordinator),
        MicroclimateBiasSensor(coordinator),
        MicroclimateMAE1hSensor(coordinator),
        MicroclimateMAE12hSensor(coordinator),
        MicroclimateBias12hSensor(coordinator),
        MicroclimateTotalPairsSensor(coordinator),
        MicroclimateSourcesSensor(coordinator),
        MicroclimateTopSourceSensor(coordinator),
        MicroclimateCalibrationStatusSensor(coordinator),
    ]

    # Per-source MAE sensors (one entity per forecast source, graphable individually)
    status = coordinator.data.status
    if status and "regression_models" in status:
        for source_name in status["regression_models"]:
            entities.append(MicroclimateSourceMAESensor(coordinator, source_name))

    async_add_entities(entities)


class _MicroclimateSensor(CoordinatorEntity[MicroclimateCoordinator], SensorEntity):
    """Base class for Microclimate sensors."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: MicroclimateCoordinator, suffix: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{coordinator.client.unique_id}_{suffix}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.client.unique_id)},
        }

    def _accuracy(self) -> dict | None:
        return self.coordinator.data.accuracy

    def _status(self) -> dict | None:
        return self.coordinator.data.status

    def _horizon_bucket(self, label: str) -> dict | None:
        acc = self._accuracy()
        if not acc or "by_horizon" not in acc:
            return None
        for bucket in acc["by_horizon"]:
            if bucket.get("horizon") == label:
                return bucket
        return None


class MicroclimateMAESensor(_MicroclimateSensor):
    """Overall ensemble MAE."""

    _attr_name = "Forecast MAE"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:target"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "mae")

    @property
    def native_value(self) -> float | None:
        acc = self._accuracy()
        return acc["mae"] if acc and "mae" in acc else None

    @property
    def extra_state_attributes(self) -> dict | None:
        acc = self._accuracy()
        if not acc:
            return None
        return {
            "rmse": acc.get("rmse"),
            "total_pairs": acc.get("total_pairs"),
        }


class MicroclimateBiasSensor(_MicroclimateSensor):
    """Overall ensemble bias."""

    _attr_name = "Forecast Bias"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:swap-vertical"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "bias")

    @property
    def native_value(self) -> float | None:
        acc = self._accuracy()
        return acc["bias"] if acc and "bias" in acc else None


class MicroclimateMAE1hSensor(_MicroclimateSensor):
    """MAE for 0-1h horizon (nowcast accuracy)."""

    _attr_name = "Forecast MAE 0-1h"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:clock-fast"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "mae_1h")

    @property
    def native_value(self) -> float | None:
        bucket = self._horizon_bucket("0-1h")
        return bucket["mae"] if bucket else None

    @property
    def extra_state_attributes(self) -> dict | None:
        bucket = self._horizon_bucket("0-1h")
        if not bucket:
            return None
        return {"bias": bucket.get("bias"), "samples": bucket.get("samples")}


class MicroclimateMAE12hSensor(_MicroclimateSensor):
    """MAE for 12-24h horizon."""

    _attr_name = "Forecast MAE 12-24h"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:clock-outline"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "mae_12h")

    @property
    def native_value(self) -> float | None:
        bucket = self._horizon_bucket("12-24h")
        return bucket["mae"] if bucket else None

    @property
    def extra_state_attributes(self) -> dict | None:
        bucket = self._horizon_bucket("12-24h")
        if not bucket:
            return None
        return {"bias": bucket.get("bias"), "samples": bucket.get("samples")}


class MicroclimateBias12hSensor(_MicroclimateSensor):
    """Bias for 12-24h horizon."""

    _attr_name = "Forecast Bias 12-24h"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:swap-vertical"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "bias_12h")

    @property
    def native_value(self) -> float | None:
        bucket = self._horizon_bucket("12-24h")
        return bucket["bias"] if bucket else None


class MicroclimateTotalPairsSensor(_MicroclimateSensor):
    """Total forecast-observation pairs tracked."""

    _attr_name = "Tracked Pairs"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_icon = "mdi:counter"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "total_pairs")

    @property
    def native_value(self) -> int | None:
        acc = self._accuracy()
        return acc["total_pairs"] if acc and "total_pairs" in acc else None


class MicroclimateSourcesSensor(_MicroclimateSensor):
    """Number of active forecast sources with regression models."""

    _attr_name = "Active Sources"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:weather-cloudy-arrow-right"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "sources")

    @property
    def native_value(self) -> int | None:
        status = self._status()
        if status and "regression_loaded" in status:
            return len(status["regression_loaded"])
        return None

    @property
    def extra_state_attributes(self) -> dict | None:
        status = self._status()
        if not status:
            return None
        attrs = {}
        if "regression_loaded" in status:
            attrs["regression_sources"] = status["regression_loaded"]
        if "precip_calibration_loaded" in status:
            attrs["precip_calibration_sources"] = status["precip_calibration_loaded"]
        return attrs if attrs else None


class MicroclimateTopSourceSensor(_MicroclimateSensor):
    """The source currently receiving the highest ensemble weight."""

    _attr_name = "Top Source"
    _attr_icon = "mdi:trophy"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "top_source")

    @property
    def native_value(self) -> str | None:
        status = self._status()
        if not status:
            return None
        models = status.get("regression_models", {})
        if not models:
            return None
        best = min(models.items(), key=lambda x: x[1].get("cv_mae", 999))
        return best[0]


class MicroclimateSourceMAESensor(_MicroclimateSensor):
    """Per-source regression CV MAE — one entity per forecast source."""

    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:chart-line"

    def __init__(self, coordinator: MicroclimateCoordinator, source_name: str) -> None:
        super().__init__(coordinator, f"source_mae_{source_name}")
        self._source_name = source_name
        self._attr_name = f"MAE {source_name}"

    @property
    def native_value(self) -> float | None:
        status = self._status()
        if not status:
            return None
        model = status.get("regression_models", {}).get(self._source_name)
        if not model:
            return None
        return model.get("cv_mae")

    @property
    def extra_state_attributes(self) -> dict | None:
        status = self._status()
        if not status:
            return None
        model = status.get("regression_models", {}).get(self._source_name)
        if not model:
            return None
        return {
            "n_samples": model.get("n_samples"),
            "n_features": model.get("n_features"),
            "trained_at": model.get("trained_at"),
        }


class MicroclimateCalibrationStatusSensor(_MicroclimateSensor):
    """Background task status (calibration, backfill, etc)."""

    _attr_name = "Calibration Status"
    _attr_icon = "mdi:cog-sync"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "calibration_status")

    @property
    def native_value(self) -> str | None:
        status = self._status()
        if not status:
            return None
        bg = status.get("background_task", {})
        if isinstance(bg, str):
            return bg
        return bg.get("state", "unknown")

    @property
    def extra_state_attributes(self) -> dict | None:
        status = self._status()
        if not status:
            return None
        bg = status.get("background_task", {})
        if isinstance(bg, str):
            return None
        attrs = {}
        if "task" in bg:
            attrs["task"] = bg["task"]
        if "full" in bg:
            attrs["full"] = bg["full"]
        return attrs if attrs else None
