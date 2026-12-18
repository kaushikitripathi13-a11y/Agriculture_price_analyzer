"""
merge_data.py

Joins your price data (which already has Lag/Rolling/Target features built
in) with the fetched weather data, on (Market, Date).

Usage:
    python scripts/merge_data.py

Requires:
    data/raw/price_data.csv         (your uploaded file)
    data/processed/weather_raw.csv  (from ingest_weather.py)

Output:
    data/processed/merged.csv
"""

import sys
import os
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config


def main():
    for path in [config.RAW_PRICE_FILE, config.RAW_WEATHER_FILE]:
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Missing {path}. Run ingest_weather.py first "
                f"(price_data.csv should already be in data/raw/)."
            )

    prices = pd.read_csv(config.RAW_PRICE_FILE, parse_dates=[config.DATE_COL])
    weather = pd.read_csv(config.RAW_WEATHER_FILE, parse_dates=["date"])

    merged = prices.merge(
        weather,
        left_on=[config.MARKET_COL, config.DATE_COL],
        right_on=["market", "date"],
        how="left",
    )
    merged = merged.drop(columns=["market", "date"])

    n_missing = merged["rainfall_mm"].isna().sum()
    if n_missing:
        print(
            f"Note: {n_missing:,} of {len(merged):,} rows have no matching "
            f"weather record (date outside fetched range, or a geocode/fetch "
            f"miss for that market)."
        )

    # A few extra weather-derived features, useful for the correlation
    # analysis tab of the dashboard. Price lags/rolling stats are already
    # in your file, so we don't redo those here.
    merged = merged.sort_values([config.COMMODITY_COL, config.MARKET_COL, config.DATE_COL])
    group_cols = [config.COMMODITY_COL, config.MARKET_COL]
    merged["rainfall_roll_sum_7"] = (
        merged.groupby(group_cols)["rainfall_mm"]
        .transform(lambda s: s.rolling(7, min_periods=1).sum())
    )
    merged["rainfall_roll_sum_14"] = (
        merged.groupby(group_cols)["rainfall_mm"]
        .transform(lambda s: s.rolling(14, min_periods=1).sum())
    )

    os.makedirs(os.path.dirname(config.MERGED_FILE), exist_ok=True)
    merged.to_csv(config.MERGED_FILE, index=False)
    print(f"Saved merged dataset ({len(merged):,} rows) to {config.MERGED_FILE}")
    print("\nColumns:", list(merged.columns))


if __name__ == "__main__":
    main()
