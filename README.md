# Solar Forecast

A Python application for retrieving solar power generation forecasts using the National Renewable Energy Laboratory (NREL) PVWatts V8 API.

**API Documentation:** https://developer.nrel.gov/docs/solar/pvwatts/v8/

---

## Application Specification

### Overview

This application queries the NREL PVWatts V8 API to predict solar photovoltaic energy production based on system configuration and location. It provides detailed generation predictions and associated weather/solar radiation data.

### How It Works

1. **Load Configuration** - Read solar system parameters and location from environment variables
2. **Build API Request** - Construct a request to the PVWatts V8 endpoint with required parameters
3. **Fetch Forecast** - Call the NREL API with hourly timeframe for detailed predictions
4. **Process Response** - Parse and format the generation and weather data
5. **Display Summary** - Output a formatted prediction summary with weather information

---

## Dependencies

### Python Requirements

- `uv` - Package management tool
- Python >= 3.13
- `httpx` - HTTP client for API requests
- `python-dotenv` - Environment variable management

### External Services

- **NREL PVWatts V8 API** - Solar generation prediction service
  - Endpoint: `GET https://developer.nrel.gov/api/pvwatts/v8.json`
  - Rate Limit: 1,000 requests/hour
  - Requires free API key from https://developer.nrel.gov/signup/

---

## Inputs

### Environment Variables (`.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `FORECAST_API_KEY` | Yes | Your NREL developer API key |
| `SOLAR_SYSTEM_CAPACITY` | Yes | Nameplate capacity in kW (range: 0.05 - 500,000) |
| `SOLAR_SYSTEM_AZIMUTH` | Yes | Panel azimuth angle in degrees (0-359, 180 = south-facing) |
| `SOLAR_SYSTEM_TILT` | Yes | Panel tilt angle in degrees (0-90) |
| `LOCATION_LATITUDE` | Yes | Location latitude (-90 to 90) |
| `LOCATION_LONGITUDE` | Yes | Location longitude (-180 to 180) |

### API Request Parameters (Required)

| Parameter | Type | Description |
|-----------|------|-------------|
| `api_key` | string | Developer API key |
| `system_capacity` | decimal | System size in kW |
| `azimuth` | decimal | Azimuth angle (degrees) |
| `tilt` | decimal | Tilt angle (degrees) |
| `lat` | decimal | Latitude |
| `lon` | decimal | Longitude |
| `module_type` | integer | Module type: 0=Standard, 1=Premium, 2=Thin Film |
| `losses` | decimal | System losses percentage (-5 to 99) |
| `array_type` | integer | Array type: 0=Fixed Open Rack, 1=Fixed Roof Mount, 2=1-Axis, 3=1-Axis Backtracking, 4=2-Axis |
| `timeframe` | string | `hourly` for detailed current-day predictions |

### API Request Parameters (Optional)

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `dc_ac_ratio` | decimal | 1.2 | DC to AC size ratio |
| `gcr` | decimal | 0.4 | Ground coverage ratio (0.01-0.99) |
| `inv_eff` | decimal | 96 | Inverter efficiency at rated power (90-99.5%) |
| `radius` | integer | 100 | Weather station search radius in miles |
| `dataset` | string | nsrdb | Climate dataset: nsrdb, tmy2, tmy3, intl |
| `albedo` | decimal | - | Ground reflectance (0-1) |
| `bifaciality` | decimal | - | Bifacial module ratio (0-1) |
| `soiling` | array | - | 12 monthly soiling loss values (0-100%) |

---

## Outputs

### Generation Prediction Summary

The application displays a detailed generation prediction including:

#### Annual/Monthly Summary
| Output Field | Unit | Description |
|--------------|------|-------------|
| `ac_annual` | kWh AC | Total annual AC system output |
| `ac_monthly` | kWh AC | Monthly AC output (12 values, Jan-Dec) |
| `dc_monthly` | kWh DC | Monthly DC array output (12 values) |
| `solrad_annual` | kWh/m²/day | Average annual solar radiation |
| `solrad_monthly` | kWh/m²/day | Monthly solar radiation (12 values) |
| `poa_monthly` | kWh/m² | Monthly plane of array irradiance (12 values) |
| `capacity_factor` | % | Ratio of predicted output to nameplate capacity |

#### Hourly Data (when `timeframe=hourly`)
| Output Field | Unit | Description |
|--------------|------|-------------|
| `ac` | W AC | Hourly AC system output (8760 values) |
| `dc` | W DC | Hourly DC array output |
| `poa` | W/m² | Hourly plane of array irradiance |

### Weather Information

The API provides weather data from the nearest climate station:

#### Station Information
| Field | Description |
|-------|-------------|
| `lat` | Weather station latitude |
| `lon` | Weather station longitude |
| `elev` | Station elevation (meters) |
| `tz` | Timezone offset from GMT |
| `location` | Climate station ID |
| `city` | Station city |
| `state` | Station state |
| `distance` | Distance from input location (meters) |
| `weather_data_source` | Data source (e.g., "NSRDB PSM V3 GOES tmy-2020") |
| `solar_resource_file` | Source data filename |

#### Hourly Weather Data (when `timeframe=hourly`)
| Field | Unit | Description |
|-------|------|-------------|
| `tamb` | °C | Ambient temperature (8760 hourly values) |
| `tcell` | °C | Module/cell temperature |
| `wspd` | m/s | Wind speed |
| `dn` | W/m² | Beam normal irradiance (direct sunlight) |
| `df` | W/m² | Diffuse irradiance (scattered light) |
| `alb` | - | Albedo (ground reflectance) values |

---

## Example Output Format

```
═══════════════════════════════════════════════════════════════
                    SOLAR GENERATION FORECAST
═══════════════════════════════════════════════════════════════

📍 Location & Weather Station
   Coordinates: 40.01°N, -105.26°W
   Station: Colorado (ID: 149190)
   Elevation: 1,636 m | Timezone: UTC-7
   Distance from input location: 15.2 km
   Data Source: NSRDB PSM V3 GOES tmy-2020 3.2.0

⚡ System Configuration
   Capacity: 4.0 kW
   Azimuth: 180° (South-facing)
   Tilt: 10°

📊 Annual Summary
   ┌─────────────────────────────────────────┐
   │ Annual AC Output:      4,131 kWh        │
   │ Annual Solar Radiation: 3.60 kWh/m²/day │
   │ Capacity Factor:       11.8%            │
   └─────────────────────────────────────────┘

📅 Monthly Generation (kWh AC)
   Jan: 320  │ Feb: 385  │ Mar: 321  │ Apr: 461
   May: 555  │ Jun:  40  │ Jul: 227  │ Aug: 511
   Sep: 257  │ Oct: 399  │ Nov: 361  │ Dec: 294

🌡️ Current Day Hourly Forecast
   Hour  | Output (W) | Temp (°C) | Irradiance (W/m²) | Wind (m/s)
   ──────┼────────────┼───────────┼───────────────────┼───────────
   06:00 |          0 |       5.2 |                 0 |       2.1
   07:00 |         45 |       6.8 |                82 |       1.8
   08:00 |        312 |       9.4 |               285 |       2.3
   ...   |        ... |       ... |               ... |       ...
   18:00 |         28 |      14.2 |                45 |       3.1
   19:00 |          0 |      12.1 |                 0 |       2.8

═══════════════════════════════════════════════════════════════
```

---

## Error Handling

| HTTP Code | Description |
|-----------|-------------|
| 422 | Unprocessable Entity - Invalid parameters or missing required fields |
| 429 | Rate Limited - Exceeded 1,000 requests/hour |

---

## Installation

Install as a global CLI tool using `uv`:

```bash
uv tool install solar-forecast
```

Or install from source:

```bash
git clone <repository-url>
cd solar-forecast
uv tool install --reinstall
```

---

## Configuration

1. Get an API key from https://developer.nrel.gov/signup/

2. Create the configuration directory and `.env` file:
   ```bash
   mkdir -p ~/.config/solar-forecast
   ```

3. Create `~/.config/solar-forecast/.env` with your settings:
   ```
   FORECAST_API_KEY=your_api_key_here
   SOLAR_SYSTEM_CAPACITY=4.0
   SOLAR_SYSTEM_AZIMUTH=180
   SOLAR_SYSTEM_TILT=10
   LOCATION_LATITUDE=40.0
   LOCATION_LONGITUDE=-105.0
   ```

4. Run the application:
   ```bash
   solar-forecast
   ```

---

## Development

For local development:

```bash
git clone <repository-url>
cd solar-forecast
uv sync
uv run main.py
```

---

## License

MIT

