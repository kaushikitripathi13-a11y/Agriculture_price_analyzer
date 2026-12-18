"""
Central configuration — matched to the actual uploaded price_data.csv
(market-level data, no State column; already has lag/rolling features
and a Target_Price column built in).
"""

RAW_PRICE_FILE = "data/raw/price_data.csv"
RAW_WEATHER_FILE = "data/processed/weather_raw.csv"
MERGED_FILE = "data/processed/merged.csv"

DATE_COL = "Arrival_Date"
MARKET_COL = "Market"
COMMODITY_COL = "Commodity"

# --- Market -> (lat, lon) lookup ------------------------------------------
# Pre-filled from manual lookup (Agmarknet market directories). If you add
# more markets later, either add them here manually, or let
# scripts/geocode_markets.py try the free Open-Meteo geocoding API for you.
#
# Puwaha's exact district wasn't confirmed during lookup — it's in Uttar
# Pradesh, coordinates below are a reasonable regional approximation.
# Worth double-checking / refining before your final submission.

MARKET_COORDS = {
    "Bishnupur (Bankura)": (23.2324, 87.0710),  # Bankura district, West Bengal
    "Khatra": (23.0098, 86.8575),               # Bankura district, West Bengal
    "Champadanga": (22.9300, 88.0800),          # Hooghly district, West Bengal
    "Kalipur": (22.9012, 88.3929),              # Hooghly district, West Bengal
    "Gulavati": (28.4039, 77.8498),             # Bulandshahr district, Uttar Pradesh
    "Sambhal": (28.5800, 78.5500),              # Sambhal district, Uttar Pradesh
    "Puwaha": (27.8817, 79.9092),               # Uttar Pradesh (approximate — verify)
}

START_DATE = "2022-01-31"
END_DATE = "2025-10-19"
