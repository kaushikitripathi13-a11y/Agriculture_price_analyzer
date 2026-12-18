"""
ingest_weather.py

Fetches daily historical weather (max/min temperature, rainfall) for each
market in config.MARKET_COORDS, using the free Open-Meteo historical
archive API (no key required).

If a market in your price data isn't in config.MARKET_COORDS yet, this
script tries to auto-geocode it using Open-Meteo's free geocoding API
before giving up on it.

Usage:
    python scripts/ingest_weather.py

Output:
    data/processed/weather_raw.csv with columns:
    market, date, temp_max, temp_min, rainfall_mm
"""

import sys
import os
import time
import requests
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"


def geocode_market(market_name: str):
    """Best-effort lookup for a market not already in config.MARKET_COORDS."""
    # Strip parenthetical district hints like "Bishnupur (Bankura)" -> "Bishnupur"
    clean_name = market_name.split("(")[0].strip()
    try:
        resp = requests.get(
            GEOCODE_URL,
            params={"name": clean_name, "country": "IN", "count": 1},
            timeout=15,
        )
        resp.raise_for_status()
        results = resp.json().get("results")
        if results:
            r = results[0]
            return (r["latitude"], r["longitude"])
    except requests.RequestException:
        pass
    return None


def fetch_weather_for_market(market: str, lat: float, lon: float) -> pd.DataFrame:
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": config.START_DATE,
        "end_date": config.END_DATE,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "Asia/Kolkata",
    }
    resp = requests.get(ARCHIVE_URL, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    daily = data.get("daily", {})
    df = pd.DataFrame(
        {
            "date": daily.get("time", []),
            "temp_max": daily.get("temperature_2m_max", []),
            "temp_min": daily.get("temperature_2m_min", []),
            "rainfall_mm": daily.get("precipitation_sum", []),
        }
    )
    df["market"] = market
    return df


def get_markets_from_price_data():
    df = pd.read_csv(config.RAW_PRICE_FILE)
    return sorted(df[config.MARKET_COL].unique())


def main():
    markets = get_markets_from_price_data()
    print(f"Found {len(markets)} markets in price data: {markets}")

    coords_map = dict(config.MARKET_COORDS)

    # Auto-geocode anything missing
    for m in markets:
        if m not in coords_map:
            print(f"'{m}' not in config.MARKET_COORDS — trying to geocode ...")
            result = geocode_market(m)
            if result:
                coords_map[m] = result
                print(f"  Found: {result}")
            else:
                print(f"  Could not geocode '{m}'. Add it manually to config.MARKET_COORDS.")

    frames = []
    for market in markets:
        if market not in coords_map:
            print(f"Skipping {market}: no coordinates available")
            continue

        lat, lon = coords_map[market]
        print(f"Fetching weather for {market} ({lat}, {lon}) ...")
        try:
            df = fetch_weather_for_market(market, lat, lon)
            frames.append(df)
            print(f"  {len(df):,} daily records")
        except requests.RequestException as e:
            print(f"  Failed for {market}: {e}")

        time.sleep(1)  # be polite to the free API

    if not frames:
        print("No weather data fetched.")
        return

    weather_df = pd.concat(frames, ignore_index=True)
    weather_df["date"] = pd.to_datetime(weather_df["date"])

    os.makedirs(os.path.dirname(config.RAW_WEATHER_FILE), exist_ok=True)
    weather_df.to_csv(config.RAW_WEATHER_FILE, index=False)
    print(f"\nSaved weather data to {config.RAW_WEATHER_FILE}")


if __name__ == "__main__":
    main()
