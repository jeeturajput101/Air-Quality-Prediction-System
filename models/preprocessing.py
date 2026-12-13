"""Data loading and preprocessing for the AQI forecasting pipeline.

Forecasting setup: the model predicts NEXT-DAY AQI. Features describe the
latest observation (day t): pollutant and weather measurements plus a
city-level baseline, and the calendar of the TARGET day (t+1). The target
is the AQI computed for day t+1. This avoids the leakage of the earlier
same-day setup, where AQI was predicted from the very PM2.5/PM10 values
that deterministically produce it.
"""

import os

import numpy as np
import pandas as pd

BASE_DATASET = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "dataset", "air_quality.csv",
)

POLLUTANTS = ["pm25", "pm10", "no2", "so2", "co", "o3"]
WEATHER = ["temperature", "humidity"]

# Calendar features of the TARGET day (t+1). Hour is excluded: the bundled
# data is daily, so hour carries no information and would mismatch between
# training (midnight timestamps) and inference (current time).
TARGET_CAL_FEATURES = ["target_dow", "target_month", "target_doy"]

# Feature columns used by the next-day forecast model, in stable order.
FORECAST_FEATURES = POLLUTANTS + WEATHER + TARGET_CAL_FEATURES + [
    "city_mean_aqi"]


def load_dataset(path=BASE_DATASET):
    df = pd.read_csv(path)
    df.columns = [str(c).strip().lower() for c in df.columns]
    # Accept common aliases.
    rename = {"pm2.5": "pm25", "pm2_5": "pm25", "no_2": "no2",
              "so_2": "so2", "temp": "temperature",
              "datetime": "timestamp", "location": "city"}
    df = df.rename(columns=rename)
    return df


def compute_aqi(df):
    """Compute a US-EPA-style AQI from pollutant concentrations.

    PM2.5 (µg/m³): 0-12 / 12.1-35.4 / 35.5-55.4 / 55.5-150.4 / 150.5-250.4 / 250.5-500
    PM10  (µg/m³): 0-54 / 55-154 / 155-254 / 255-354 / 355-424 / 425-604
    Simplified piecewise-linear AQI; returns values in 0-500.
    """
    def piecewise(x, breaks, aqi_vals):
        return np.interp(x, breaks, aqi_vals, left=aqi_vals[0], right=aqi_vals[-1])

    pm25 = df["pm25"].clip(lower=0)
    pm10 = df["pm10"].clip(lower=0)
    aqi_pm25 = piecewise(pm25, [0, 12.0, 35.4, 55.4, 150.4, 250.4, 500.5],
                         [0, 50, 100, 150, 200, 300, 500])
    aqi_pm10 = piecewise(pm10, [0, 54, 154, 254, 354, 424, 604, 1004],
                         [0, 50, 100, 150, 200, 300, 400, 500])
    return np.maximum(aqi_pm25, aqi_pm10)


def clean(df):
    """Clean the dataframe: coerce numerics, fill/drop missing, drop dupes."""
    df = df.copy()
    for col in POLLUTANTS + WEATHER:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    # Drop rows missing core pollutants; forward/back fill weather.
    df = df.dropna(subset=["pm25", "pm10"])
    for col in WEATHER:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())
    df = df.drop_duplicates()
    return df.reset_index(drop=True)


def add_time_features(df):
    """Add calendar features from a timestamp/date column."""
    df = df.copy()
    ts = None
    if "timestamp" in df.columns:
        ts = pd.to_datetime(df["timestamp"], errors="coerce")
    elif "date" in df.columns:
        ts = pd.to_datetime(df["date"], errors="coerce")
    if ts is None or ts.isna().all():
        df["hour"] = 12
        df["day_of_week"] = 2
        df["month"] = 6
        df["day_of_year"] = 160
        return df
    df["hour"] = ts.dt.hour.fillna(12)
    df["day_of_week"] = ts.dt.day_of_week.fillna(2)
    df["month"] = ts.dt.month.fillna(6)
    df["day_of_year"] = ts.dt.day_of_year.fillna(160)
    return df


def feature_columns(df):
    """Numeric feature columns actually present in the data."""
    cols = [c for c in POLLUTANTS + WEATHER +
            ["hour", "day_of_week", "month", "day_of_year"] if c in df.columns]
    return cols


def _obs_timestamps(df):
    """Best-effort parse of the observation timestamp/date column."""
    if "timestamp" in df.columns:
        return pd.to_datetime(df["timestamp"], errors="coerce")
    if "date" in df.columns:
        return pd.to_datetime(df["date"], errors="coerce")
    return pd.Series(pd.NaT, index=df.index)


def build_forecast_frame(df):
    """Build the supervised frame for next-day AQI forecasting.

    Returns a DataFrame with:
      - feature columns: today's pollutants/weather and target-day calendar
        features (``city_mean_aqi`` is added later by the trainer — it must
        be computed on the train split only to avoid leakage)
      - ``target_aqi``: AQI observed on the following day for the same city
      - ``_city`` / ``_ts``: grouping/sort helpers (not model features)

    Rows without a following observation (last row per city) are dropped.
    """
    df = clean(df)
    if df.empty:
        return df
    df["aqi"] = compute_aqi(df)
    df["_ts"] = _obs_timestamps(df)
    df["_city"] = (df["city"].fillna("Default Station")
                   if "city" in df.columns else "Default Station")
    df = df.sort_values(["_city", "_ts"], kind="stable").reset_index(drop=True)

    # Fill any remaining gaps in pollutants with column medians so the
    # feature matrix has no NaNs.
    for col in POLLUTANTS + WEATHER:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median()).fillna(0.0)

    grouped = df.groupby("_city", sort=False)
    df["target_aqi"] = grouped["aqi"].shift(-1)

    target_day = (df["_ts"] + pd.Timedelta(days=1)).dt.normalize()
    df["target_dow"] = target_day.dt.dayofweek
    df["target_month"] = target_day.dt.month
    df["target_doy"] = target_day.dt.dayofyear
    for col, default in (("target_dow", 2), ("target_month", 6),
                         ("target_doy", 160)):
        df[col] = df[col].fillna(default)

    return df.dropna(subset=["target_aqi"]).reset_index(drop=True)
