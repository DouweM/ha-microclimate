"""Sensor platform for Microclimate diagnostics."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONCENTRATION_MICROGRAMS_PER_CUBIC_METER, PERCENTAGE, UV_INDEX, UnitOfLength, UnitOfTemperature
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
        MicroclimateMAE7dSensor(coordinator),
        MicroclimateBiasSensor(coordinator),
        MicroclimateMAE1hSensor(coordinator),
        MicroclimateMAE12hSensor(coordinator),
        MicroclimateBias12hSensor(coordinator),
        MicroclimateTotalPairsSensor(coordinator),
        MicroclimateSourcesSensor(coordinator),
        MicroclimateTopSourceSensor(coordinator),
        MicroclimateCalibrationStatusSensor(coordinator),
        MicroclimateDailyHighCorrectionSensor(coordinator),
        MicroclimateCalibrationAgeSensor(coordinator),
        MicroclimateMinutesUntilRainSensor(coordinator),
        MicroclimateNowcastHeadlineSensor(coordinator),
        MicroclimateAQISensor(coordinator),
        MicroclimateAirCategorySensor(coordinator),
        MicroclimatePollutantSensor(coordinator, "pm2_5", "PM2.5", SensorDeviceClass.PM25),
        MicroclimatePollutantSensor(coordinator, "pm10", "PM10", SensorDeviceClass.PM10),
        MicroclimatePollutantSensor(coordinator, "o3", "Ozone", SensorDeviceClass.OZONE),
        MicroclimatePollutantSensor(coordinator, "no2", "NO2", SensorDeviceClass.NITROGEN_DIOXIDE),
        MicroclimateOvernightRainRiskSensor(coordinator),
        MicroclimateAlertsSensor(coordinator),
        MicroclimateOfficialSensor(coordinator, "official_uv_index", "Official UV index", "uv_index", "mdi:sun-wireless"),
        MicroclimateOfficialSensor(coordinator, "official_air_index", "Official air index", "air_index", "mdi:air-filter"),
        MicroclimateOfficialSensor(coordinator, "hoy_no_circula", "Hoy No Circula", "hoy_no_circula", "mdi:car-off"),
        MicroclimateContingencySensor(coordinator),
        MicroclimateLightningSensor(coordinator),
        MicroclimateLightningDistanceSensor(coordinator),
    ]

    # Per-source sensors (one set of entities per forecast source, individually graphable)
    source_names: set[str] = set()
    if coordinator.data.sources:
        source_names.update(s["name"] for s in coordinator.data.sources if "name" in s)
    if coordinator.data.ensemble_weights:
        source_names.update(coordinator.data.ensemble_weights.keys())

    for source_name in sorted(source_names):
        entities.append(MicroclimateSourceMAESensor(coordinator, source_name))
        entities.append(MicroclimateSourceBiasSensor(coordinator, source_name))
        entities.append(MicroclimateSourceWeightSensor(coordinator, source_name))
        entities.append(MicroclimateSourceSamplesSensor(coordinator, source_name))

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


class MicroclimateMAE7dSensor(_MicroclimateSensor):
    """Rolling 7-day ensemble MAE — shows recent forecast accuracy."""

    _attr_name = "Forecast MAE (7d)"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:target"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "mae_7d")

    @property
    def native_value(self) -> float | None:
        acc = self._accuracy()
        if not acc:
            return None
        period = acc.get("by_period", {}).get("7d")
        if period:
            return period["mae"]
        # Fall back to overall MAE if windowed data not available yet
        return acc.get("mae")

    @property
    def extra_state_attributes(self) -> dict | None:
        acc = self._accuracy()
        if not acc:
            return None
        periods = acc.get("by_period", {})
        attrs: dict = {}
        for label in ("24h", "7d", "30d"):
            p = periods.get(label)
            if p:
                attrs[f"mae_{label}"] = p["mae"]
                attrs[f"bias_{label}"] = p["bias"]
        attrs["total_pairs"] = acc.get("total_pairs")
        return attrs if attrs else None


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
    """Number of active calibrated forecast sources."""

    _attr_name = "Active Sources"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:weather-cloudy-arrow-right"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "sources")

    @property
    def native_value(self) -> int | None:
        sources = self.coordinator.data.sources
        if sources is not None:
            return len(sources)
        return None

    @property
    def extra_state_attributes(self) -> dict | None:
        attrs = {}
        sources = self.coordinator.data.sources
        if sources:
            attrs["sources"] = [s["name"] for s in sources if "name" in s]
        status = self._status()
        if status and "precip_calibration_loaded" in status:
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
        weights = self.coordinator.data.ensemble_weights
        if not weights:
            return None
        return max(weights.items(), key=lambda x: x[1])[0]

    @property
    def extra_state_attributes(self) -> dict | None:
        weights = self.coordinator.data.ensemble_weights
        if not weights:
            return None
        return {"weight": round(max(weights.values()) * 100, 1)}


class MicroclimateMinutesUntilRainSensor(_MicroclimateSensor):
    """Minutes until rain starts (from blended minutely nowcast). None when no rain expected."""

    _attr_name = "Minutes until rain"
    _attr_native_unit_of_measurement = "min"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:weather-pouring"
    # Not a diagnostic — this is user-facing
    _attr_entity_category = None

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "minutes_until_rain")

    @property
    def native_value(self) -> int | None:
        nc = self.coordinator.data.nowcast
        if not nc:
            return None
        return nc.get("minutes_until_rain")

    @property
    def extra_state_attributes(self) -> dict | None:
        nc = self.coordinator.data.nowcast
        if not nc:
            return None
        attrs: dict = {}
        if nc.get("sources"):
            attrs["sources"] = nc["sources"]
        if nc.get("generated_at"):
            attrs["generated_at"] = nc["generated_at"]
        # Surface the next 60 min so cards/automations can graph intensity
        minutes = nc.get("minutes") or []
        if minutes:
            attrs["minutes"] = minutes
        return attrs if attrs else None


class MicroclimateNowcastHeadlineSensor(_MicroclimateSensor):
    """Human-readable nowcast headline, e.g. "Rain expected in ~12 min"."""

    _attr_name = "Rain headline"
    _attr_icon = "mdi:cloud-alert-outline"
    _attr_entity_category = None

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "nowcast_headline")

    @property
    def native_value(self) -> str | None:
        nc = self.coordinator.data.nowcast
        if not nc:
            return None
        return nc.get("headline")


class _MicroclimateAirSensor(_MicroclimateSensor):
    """Base class for air-quality sensors: a regional model estimate, not a local measurement."""

    _attr_entity_category = None

    def _current(self) -> dict | None:
        air = self.coordinator.data.air
        return air.get("current") if air else None


class MicroclimateAQISensor(_MicroclimateAirSensor):
    """US EPA air quality index, with the next day's peak as attributes."""

    _attr_name = "Air quality index"
    _attr_device_class = SensorDeviceClass.AQI
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "air_quality_index")

    @property
    def native_value(self) -> int | None:
        current = self._current()
        return current.get("aqi") if current else None

    @property
    def extra_state_attributes(self) -> dict | None:
        air = self.coordinator.data.air
        if not air:
            return None
        peak = air.get("peak_24h") or {}
        current = air.get("current") or {}
        return {
            "provider": air.get("provider"),
            "dominant_pollutant": current.get("dominant"),
            "peak_24h": peak.get("aqi"),
            "peak_24h_at": peak.get("timestamp"),
            "peak_24h_category": peak.get("category"),
        }


class MicroclimateAirCategorySensor(_MicroclimateAirSensor):
    """US EPA category name, e.g. "Moderate"."""

    _attr_name = "Air quality"
    _attr_icon = "mdi:air-filter"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "air_quality_category")

    @property
    def native_value(self) -> str | None:
        current = self._current()
        return current.get("category") if current else None


class MicroclimatePollutantSensor(_MicroclimateAirSensor):
    """One pollutant's concentration."""

    _attr_native_unit_of_measurement = CONCENTRATION_MICROGRAMS_PER_CUBIC_METER
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: MicroclimateCoordinator, key: str, name: str, device_class: SensorDeviceClass
    ) -> None:
        super().__init__(coordinator, f"pollutant_{key}")
        self._key = key
        self._attr_name = name
        self._attr_device_class = device_class

    @property
    def native_value(self) -> float | None:
        current = self._current()
        components = current.get("components") if current else None
        return components.get(self._key) if components else None


class MicroclimateOvernightRainRiskSensor(_MicroclimateSensor):
    """Learned overnight-rain risk from /api/roof, with its verdict and reasoning as attributes."""

    _attr_name = "Overnight rain risk"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:weather-night-partly-cloudy"
    _attr_entity_category = None

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "overnight_rain_risk")

    @property
    def native_value(self) -> float | None:
        roof = self.coordinator.data.roof
        return roof.get("risk_pct") if roof else None

    @property
    def extra_state_attributes(self) -> dict | None:
        roof = self.coordinator.data.roof
        if not roof:
            return None
        keys = ("safe", "verdict", "reason", "evening_humidity_pct", "calibrated")
        return {key: roof.get(key) for key in keys}


class MicroclimateAlertsSensor(_MicroclimateSensor):
    """Number of official weather alerts in force at the station (CAP feeds, /api/alerts).

    Attributes carry the most severe one's details and the full list, so an automation can
    trigger on the count rising or on `highest_severity`.
    """

    _attr_name = "Weather alerts"
    _attr_icon = "mdi:alert"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = None

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "weather_alerts")

    @property
    def available(self) -> bool:
        alerts = self.coordinator.data.alerts if self.coordinator.data else None
        return super().available and bool(alerts and alerts.get("enabled"))

    @property
    def native_value(self) -> int | None:
        alerts = self.coordinator.data.alerts
        return alerts.get("count") if alerts else None

    @property
    def extra_state_attributes(self) -> dict | None:
        alerts = self.coordinator.data.alerts
        if not alerts:
            return None
        items = alerts.get("alerts") or []
        keys = ("event", "headline", "description", "instruction", "severity", "urgency", "onset", "expires", "sender", "web")
        top = items[0] if items else {}
        return {
            "highest_severity": alerts.get("highest_severity"),
            "headline": top.get("headline"),
            "description": top.get("description"),
            "expires": top.get("expires"),
            "alerts": [{k: a.get(k) for k in keys} for a in items],
        }


class _MicroclimateOfficialBase(_MicroclimateSensor):
    """Mexico City's official status from /api/official; unavailable where it is not enabled."""

    _attr_entity_category = None

    def _official(self) -> dict | None:
        official = self.coordinator.data.official if self.coordinator.data else None
        return official if official and official.get("enabled") else None

    @property
    def available(self) -> bool:
        return super().available and self._official() is not None


class MicroclimateOfficialSensor(_MicroclimateOfficialBase):
    """One field of /api/official: SIMAT's measured city UV index, its air index, or Hoy No Circula plates."""

    def __init__(self, coordinator: MicroclimateCoordinator, suffix: str, name: str, key: str, icon: str) -> None:
        super().__init__(coordinator, suffix)
        self._key = key
        self._attr_name = name
        self._attr_icon = icon
        if key == "uv_index":
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_native_unit_of_measurement = UV_INDEX

    @property
    def native_value(self) -> int | str | None:
        official = self._official()
        if not official:
            return None
        value = official.get(self._key)
        if self._key == "hoy_no_circula":
            return value or "none"
        return value

    @property
    def extra_state_attributes(self) -> dict | None:
        official = self._official()
        if self._key != "air_index" or not official:
            return None
        return {"risk": official.get("risk")}


class MicroclimateContingencySensor(_MicroclimateOfficialBase):
    """Environmental contingency (CAMe): "active" or "none", with the latest bulletin as attributes."""

    _attr_name = "Environmental contingency"
    _attr_icon = "mdi:smog"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "environmental_contingency")

    @property
    def native_value(self) -> str | None:
        official = self._official()
        if not official:
            return None
        c = official.get("contingency")
        return "active" if c and c.get("active") else "none"

    @property
    def extra_state_attributes(self) -> dict | None:
        official = self._official()
        c = official.get("contingency") if official else None
        if not c:
            return None
        return {k: c.get(k) for k in ("phase", "pollutant", "title", "date", "url")}


class _MicroclimateLightningBase(_MicroclimateSensor):
    """GOES lightning near the station from /api/lightning; unavailable where it is not enabled."""

    _attr_entity_category = None

    def _lightning(self) -> dict | None:
        data = self.coordinator.data.lightning if self.coordinator.data else None
        return data if data and data.get("enabled") else None

    @property
    def available(self) -> bool:
        return super().available and self._lightning() is not None


class MicroclimateLightningSensor(_MicroclimateLightningBase):
    """Pool/jacuzzi go/no-go by the 30-30 rule: unsafe, storm nearby, storms forecast, clear or unknown."""

    _attr_name = "Lightning"
    _attr_icon = "mdi:weather-lightning"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["unsafe", "storm nearby", "storms forecast", "clear", "unknown"]

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "lightning")

    @property
    def native_value(self) -> str | None:
        data = self._lightning()
        return data.get("verdict") if data else None

    @property
    def extra_state_attributes(self) -> dict | None:
        data = self._lightning()
        if not data:
            return None
        keys = (
            "safe",
            "nearest_km",
            "nearest_bearing_deg",
            "last_flash_minutes_ago",
            "strike_count",
            "nearby_count",
            "minutes_until_safe",
            "forecast_thunder_share",
            "data_age_minutes",
        )
        return {k: data.get(k) for k in keys}


class MicroclimateLightningDistanceSensor(_MicroclimateLightningBase):
    """Distance to the nearest flash in the last 30 minutes; unknown when there was none."""

    _attr_name = "Nearest lightning"
    _attr_icon = "mdi:flash"
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_native_unit_of_measurement = UnitOfLength.KILOMETERS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "nearest_lightning")

    @property
    def native_value(self) -> float | None:
        data = self._lightning()
        return data.get("nearest_km") if data else None


class _MicroclimateSourceSensor(_MicroclimateSensor):
    """Base class for per-source sensors."""

    def __init__(self, coordinator: MicroclimateCoordinator, source_name: str, suffix: str) -> None:
        super().__init__(coordinator, f"source_{suffix}_{source_name}")
        self._source_name = source_name

    def _source_info(self) -> dict | None:
        """Get this source's info from /api/sources."""
        sources = self.coordinator.data.sources
        if not sources:
            return None
        for s in sources:
            if s.get("name") == self._source_name:
                return s
        return None


class MicroclimateSourceMAESensor(_MicroclimateSourceSensor):
    """Per-source MAE."""

    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:chart-line"

    def __init__(self, coordinator: MicroclimateCoordinator, source_name: str) -> None:
        super().__init__(coordinator, source_name, "mae")
        self._attr_name = f"MAE {source_name}"

    @property
    def native_value(self) -> float | None:
        info = self._source_info()
        return info["avg_mae"] if info and info.get("avg_mae") is not None else None


class MicroclimateSourceBiasSensor(_MicroclimateSourceSensor):
    """Per-source bias."""

    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:swap-vertical"

    def __init__(self, coordinator: MicroclimateCoordinator, source_name: str) -> None:
        super().__init__(coordinator, source_name, "bias")
        self._attr_name = f"Bias {source_name}"

    @property
    def native_value(self) -> float | None:
        info = self._source_info()
        return info["avg_bias"] if info and info.get("avg_bias") is not None else None


class MicroclimateSourceWeightSensor(_MicroclimateSourceSensor):
    """Per-source ensemble weight (percentage)."""

    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:scale-balance"

    def __init__(self, coordinator: MicroclimateCoordinator, source_name: str) -> None:
        super().__init__(coordinator, source_name, "weight")
        self._attr_name = f"Weight {source_name}"

    @property
    def native_value(self) -> float | None:
        weights = self.coordinator.data.ensemble_weights
        if not weights or self._source_name not in weights:
            return None
        return round(weights[self._source_name] * 100, 1)


class MicroclimateSourceSamplesSensor(_MicroclimateSourceSensor):
    """Per-source calibration sample count."""

    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_icon = "mdi:database"

    def __init__(self, coordinator: MicroclimateCoordinator, source_name: str) -> None:
        super().__init__(coordinator, source_name, "samples")
        self._attr_name = f"Samples {source_name}"

    @property
    def native_value(self) -> int | None:
        info = self._source_info()
        return info["total_samples"] if info and info.get("total_samples") is not None else None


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
        return attrs if attrs else None


class MicroclimateDailyHighCorrectionSensor(_MicroclimateSensor):
    """Learned daily-high correction (clear-sky bucket, falling back to all-conditions)."""

    _attr_name = "Daily High Correction"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:thermometer-chevron-up"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "daily_high_correction")

    def _offsets(self) -> dict | None:
        status = self._status()
        if not status:
            return None
        calibration = status.get("calibration")
        if not isinstance(calibration, dict):
            return None
        return calibration.get("daily_max_offsets")

    @property
    def native_value(self) -> float | None:
        offsets = self._offsets()
        if not offsets:
            return None
        bucket = offsets.get("clear") or offsets.get("all")
        if not bucket:
            return None
        return bucket.get("offset_c")

    @property
    def extra_state_attributes(self) -> dict | None:
        offsets = self._offsets()
        if not offsets:
            return None
        attrs: dict = {}
        for label, bucket in offsets.items():
            if isinstance(bucket, dict) and bucket.get("offset_c") is not None:
                attrs[f"offset_{label}"] = bucket["offset_c"]
                attrs[f"samples_{label}"] = bucket.get("n")
        return attrs if attrs else None


class MicroclimateCalibrationAgeSensor(_MicroclimateSensor):
    """Hours since the rolling bias tables were last recomputed."""

    _attr_name = "Calibration Age"
    _attr_native_unit_of_measurement = "h"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:clock-check-outline"

    def __init__(self, coordinator: MicroclimateCoordinator) -> None:
        super().__init__(coordinator, "calibration_age")

    @property
    def native_value(self) -> float | None:
        status = self._status()
        if not status:
            return None
        calibration = status.get("calibration")
        if not isinstance(calibration, dict):
            return None
        return calibration.get("weights_age_hours")

    @property
    def extra_state_attributes(self) -> dict | None:
        status = self._status()
        if not status:
            return None
        calibration = status.get("calibration")
        if not isinstance(calibration, dict):
            return None
        if calibration.get("bias_window_days") is None:
            return None
        return {"bias_window_days": calibration["bias_window_days"]}
