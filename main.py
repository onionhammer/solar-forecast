"""
Solar Forecast Application

Retrieves solar power generation forecasts using the NREL PVWatts V8 API.
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

# Constants
PVWATTS_API_URL = "https://developer.nrel.gov/api/pvwatts/v8.json"
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def get_config_path() -> Path:
    """Get the path to the configuration directory."""
    return Path.home() / ".config" / "solar-forecast"


def load_config() -> dict[str, Any]:
    """Load configuration from environment variables."""
    # Load from ~/.config/solar-forecast/.env (global config)
    global_config = get_config_path() / ".env"
    load_dotenv(global_config)

    # Load from current directory .env (local config takes precedence)
    load_dotenv(override=True)

    required_vars = [
        "FORECAST_API_KEY",
        "SOLAR_SYSTEM_CAPACITY",
        "SOLAR_SYSTEM_AZIMUTH",
        "SOLAR_SYSTEM_TILT",
        "LOCATION_LATITUDE",
        "LOCATION_LONGITUDE",
    ]

    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        print(f"❌ Missing required environment variables: {', '.join(missing)}")
        config_path = get_config_path() / ".env"
        print(f"Please configure your .env file at: {config_path}")
        print("See README.md for details.")
        sys.exit(1)

    return {
        "api_key": os.getenv("FORECAST_API_KEY"),
        "system_capacity": float(os.getenv("SOLAR_SYSTEM_CAPACITY")),
        "azimuth": float(os.getenv("SOLAR_SYSTEM_AZIMUTH")),
        "tilt": float(os.getenv("SOLAR_SYSTEM_TILT")),
        "lat": float(os.getenv("LOCATION_LATITUDE")),
        "lon": float(os.getenv("LOCATION_LONGITUDE")),
        "temp_format": os.getenv("TEMP_FORMAT", "Fahrenheit"),
    }


def build_api_params(config: dict[str, Any]) -> dict[str, Any]:
    """Build the API request parameters."""
    return {
        "api_key": config["api_key"],
        "system_capacity": config["system_capacity"],
        "azimuth": config["azimuth"],
        "tilt": config["tilt"],
        "lat": config["lat"],
        "lon": config["lon"],
        "module_type": 0,  # Standard
        "losses": 14,  # Typical system losses
        "array_type": 1,  # Fixed Roof Mount
        "timeframe": "hourly",  # Get hourly data for detailed predictions
    }


def fetch_forecast(params: dict[str, Any]) -> dict[str, Any]:
    """Fetch the solar forecast from the NREL PVWatts API."""
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.get(PVWATTS_API_URL, params=params)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 422:
            error_data = e.response.json()
            errors = error_data.get("errors", ["Unknown validation error"])
            print(f"❌ API Validation Error: {', '.join(errors)}")
        elif e.response.status_code == 429:
            print("❌ Rate limit exceeded. Please wait before making more requests.")
        else:
            print(f"❌ HTTP Error: {e.response.status_code}")
        sys.exit(1)
    except httpx.RequestError as e:
        print(f"❌ Request failed: {e}")
        sys.exit(1)


def get_current_day_hours(hourly_data: list[float], now: datetime) -> list[tuple[int, float]]:
    """Extract hourly data for the current day."""
    # Calculate the starting index for the current day
    day_of_year = now.timetuple().tm_yday
    start_index = (day_of_year - 1) * 24
    end_index = start_index + 24

    if end_index > len(hourly_data):
        end_index = len(hourly_data)

    return [(hour, hourly_data[start_index + hour]) for hour in range(min(24, end_index - start_index))]


def format_direction(azimuth: float) -> str:
    """Convert azimuth angle to compass direction."""
    directions = [
        (22.5, "N"), (67.5, "NE"), (112.5, "E"), (157.5, "SE"),
        (202.5, "S"), (247.5, "SW"), (292.5, "W"), (337.5, "NW"), (360, "N")
    ]
    for threshold, direction in directions:
        if azimuth < threshold:
            return direction
    return "N"


def display_forecast(data: dict[str, Any], config: dict[str, Any]) -> None:
    """Display the formatted forecast summary."""
    station = data.get("station_info", {})
    outputs = data.get("outputs", {})
    now = datetime.now()
    convert_to_fahrenheit = config["temp_format"].lower() == "fahrenheit"

    # Header
    print("\n" + "═" * 65)
    print("                    SOLAR GENERATION FORECAST")
    print("═" * 65)

    # Location & Weather Station
    print("\n📍 Location & Weather Station")
    lat = station.get("lat", config["lat"])
    lon = station.get("lon", config["lon"])
    lat_dir = "N" if lat >= 0 else "S"
    lon_dir = "E" if lon >= 0 else "W"
    print(f"   Coordinates: {abs(lat):.2f}°{lat_dir}, {abs(lon):.2f}°{lon_dir}")

    city = station.get("city", "")
    state = station.get("state", "Unknown")
    location_id = station.get("location", "N/A")
    location_str = f"{city}, {state}" if city else state
    print(f"   Station: {location_str} (ID: {location_id})")

    elev = station.get("elev", 0)
    tz = station.get("tz", 0)
    tz_sign = "+" if tz >= 0 else ""
    print(f"   Elevation: {elev:,.0f} m | Timezone: UTC{tz_sign}{tz:.0f}")

    distance = station.get("distance", 0)
    print(f"   Distance from input location: {distance / 1000:.1f} km")

    weather_source = station.get("weather_data_source", "N/A")
    print(f"   Data Source: {weather_source}")

    # System Configuration
    print("\n⚡ System Configuration")
    print(f"   Capacity: {config['system_capacity']:.1f} kW")
    direction = format_direction(config["azimuth"])
    print(f"   Azimuth: {config['azimuth']:.0f}° ({direction}-facing)")
    print(f"   Tilt: {config['tilt']:.0f}°")

    # Annual Summary
    print("\n📊 Annual Summary")
    print("   ┌─────────────────────────────────────────┐")
    ac_annual = outputs.get("ac_annual", 0)
    print(f"   │ Annual AC Output:      {ac_annual:,.0f} kWh{' ' * (8 - len(f'{ac_annual:,.0f}'))}│")
    solrad_annual = outputs.get("solrad_annual", 0)
    print(f"   │ Annual Solar Radiation: {solrad_annual:.2f} kWh/m²/day │")
    capacity_factor = outputs.get("capacity_factor", 0)
    print(f"   │ Capacity Factor:       {capacity_factor:.1f}%{' ' * (12 - len(f'{capacity_factor:.1f}'))}│")
    print("   └─────────────────────────────────────────┘")

    # Monthly Generation
    ac_monthly = outputs.get("ac_monthly", [0] * 12)
    print("\n📅 Monthly Generation (kWh AC)")
    for row in range(3):
        parts = []
        for col in range(4):
            month_idx = row * 4 + col
            month_name = MONTH_NAMES[month_idx]
            value = ac_monthly[month_idx] if month_idx < len(ac_monthly) else 0
            parts.append(f"{month_name}: {value:>4.0f}")
        print(f"   {' │ '.join(parts)}")

    # Current Day Hourly Forecast
    print(f"\n🌡️  Today's Hourly Forecast ({now.strftime('%B %d, %Y')})")
    if convert_to_fahrenheit:
        print("   Hour  │ Output (W) │ Temp (°F) │ Irradiance (W/m²) │ Wind (m/s)")
    else:
        print("   Hour  │ Output (W) │ Temp (°C) │ Irradiance (W/m²) │ Wind (m/s)")
    print("   ──────┼────────────┼───────────┼───────────────────┼───────────")

    ac_hourly = outputs.get("ac", [])
    tamb_hourly = outputs.get("tamb", [])
    poa_hourly = outputs.get("poa", [])
    wspd_hourly = outputs.get("wspd", [])

    if ac_hourly:
        current_day_ac = get_current_day_hours(ac_hourly, now)
        current_day_tamb = get_current_day_hours(tamb_hourly, now) if tamb_hourly else [(h, 0) for h in range(24)]
        current_day_poa = get_current_day_hours(poa_hourly, now) if poa_hourly else [(h, 0) for h in range(24)]
        current_day_wspd = get_current_day_hours(wspd_hourly, now) if wspd_hourly else [(h, 0) for h in range(24)]

        # Show key daylight hours (6 AM to 8 PM)
        for hour in range(6, 21):
            if hour < len(current_day_ac):
                ac_val = current_day_ac[hour][1]
                tamb_val = current_day_tamb[hour][1] if hour < len(current_day_tamb) else 0
                poa_val = current_day_poa[hour][1] if hour < len(current_day_poa) else 0
                wspd_val = current_day_wspd[hour][1] if hour < len(current_day_wspd) else 0

                if convert_to_fahrenheit:
                    tamb_val = (tamb_val * 9/5) + 32

                print(f"   {hour:02d}:00 │ {ac_val:>10.0f} │ {tamb_val:>9.1f} │ {poa_val:>17.0f} │ {wspd_val:>9.1f}")
    else:
        print("   (Hourly data not available)")

    # Today's Summary
    if ac_hourly:
        today_total = sum(val for _, val in get_current_day_hours(ac_hourly, now)) / 1000  # Convert W to kWh
        peak_hour_data = max(get_current_day_hours(ac_hourly, now), key=lambda x: x[1])
        peak_hour, peak_output = peak_hour_data

        print("\n📈 Today's Summary")
        print(f"   Predicted Generation: {today_total:.2f} kWh")
        print(f"   Peak Output: {peak_output:.0f} W at {peak_hour:02d}:00")

        if tamb_hourly:
            day_temps = [t for _, t in get_current_day_hours(tamb_hourly, now)]
            if convert_to_fahrenheit:
                day_temps = [(temp * 9/5) + 32 for temp in day_temps]
                print(f"   Temperature Range: {min(day_temps):.1f}°F - {max(day_temps):.1f}°F")
            else:
                print(f"   Temperature Range: {min(day_temps):.1f}°C - {max(day_temps):.1f}°C")

    print("\n" + "═" * 65)


def main():
    """Main entry point for the solar forecast application."""
    print("🌞 Solar Forecast - Powered by NREL PVWatts V8")
    print("Fetching forecast data...")

    # Load configuration
    config = load_config()

    # Build API parameters
    params = build_api_params(config)

    # Fetch forecast
    data = fetch_forecast(params)

    # Check for API errors/warnings
    if data.get("errors"):
        print(f"❌ API Errors: {', '.join(data['errors'])}")
        sys.exit(1)

    if data.get("warnings"):
        for warning in data["warnings"]:
            print(f"⚠️  Warning: {warning}")

    # Display the forecast
    display_forecast(data, config)


if __name__ == "__main__":
    main()
