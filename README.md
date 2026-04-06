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

### Sensors (diagnostic)

- `sensor.microclimate_forecast_mae` -- Current ensemble forecast accuracy (MAE in degrees C)
- `sensor.microclimate_active_sources` -- Number of calibrated forecast sources
