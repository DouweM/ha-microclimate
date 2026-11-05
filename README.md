# ha-microclimate

Home Assistant custom integration for the [Microclimate](https://github.com/DouweM/microclimate) ensemble weather forecast service.

Creates a `weather` entity with hourly and daily forecasts calibrated against your personal weather station's microclimate, plus diagnostic sensors for forecast accuracy.

## Installation

### HACS (recommended)

1. Add this repository as a custom repository in HACS (Integration type)
2. Install "Microclimate"
3. Restart Home Assistant
4. Go to Settings > Integrations > Add Integration > Microclimate
5. Enter the URL of your Microclimate API (e.g., `http://localhost:8099`)

### Manual

Copy the contents of this repository into `custom_components/microclimate/` in your Home Assistant configuration directory.

## Configuration

The integration is configured through the UI. You only need the URL of your running Microclimate API server.

## Entities

### Weather

- `weather.microclimate` -- Current conditions from your PWS + calibrated hourly and daily forecasts

### Sensors

- `sensor.microclimate_minutes_until_rain` -- Minutes until rain starts, from the blended minutely nowcast
- `sensor.microclimate_rain_headline` -- Human-readable nowcast headline, e.g. "Rain expected in ~12 min"
- `sensor.microclimate_air_quality_index` -- US EPA AQI from a regional air-quality model, with the next 24 hours' peak as attributes
- `sensor.microclimate_air_quality` -- AQI category, e.g. "Moderate"
- `sensor.microclimate_pm2_5`, `_pm10`, `_ozone`, `_no2` -- Modelled pollutant concentrations
- `sensor.microclimate_overnight_rain_risk` -- Learned overnight-rain risk, with verdict and reasoning as attributes

### Sensors (diagnostic)

- `sensor.microclimate_forecast_mae_7d` -- Rolling 7-day ensemble forecast accuracy (MAE in degrees C), plus 0-1h and 12-24h horizon variants
- `sensor.microclimate_forecast_bias` -- Overall ensemble bias (degrees C)
- `sensor.microclimate_active_sources` -- Number of calibrated forecast sources
- `sensor.microclimate_top_source` -- The source currently receiving the highest ensemble weight
- `sensor.microclimate_daily_high_correction` -- Learned daily-high correction (clear-sky bucket, degrees C)
- `sensor.microclimate_calibration_age` -- Hours since the rolling bias tables were last recomputed
- `sensor.microclimate_calibration_status` -- Background task status (calibration, backfill)
- Per-source `MAE`, `Bias`, `Weight`, and `Samples` sensors for each forecast source

### Buttons

- `button.microclimate_collect_now` -- Trigger a data collection cycle
- `button.microclimate_calibrate_quick` / `button.microclimate_calibrate_full` -- Trigger recalibration (both run the same full calibration on current backends)
- `button.microclimate_backfill` -- Trigger a historical data backfill
