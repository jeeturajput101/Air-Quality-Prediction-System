"""Data loading and preprocessing for the AQI forecasting pipeline.

Forecasting setup: the model predicts AQI for day t using pollutant and
weather measurements *at time t* plus calendar features derived from the
timestamp. To avoid leakage we never feed future pollutant values; the
production path (predict.py) supplies same-day sensor readings.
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
