"""Load the trained next-day AQI forecast model and produce predictions.

The forecasting contract: predict AQI for day t+h from the latest pollutant/
weather readings (day t), the calendar of the target day, and a per-city
baseline AQI. No future pollutant values are used as inputs.
"""

import json
import os
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "saved_model", "best_model.joblib")
META_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "saved_model", "model_metadata.json")


@lru_cache(maxsize=1)
def _load_model_cached():
    if not os.path.exists(MODEL_PATH):
        return None
    with open(META_PATH, encoding="utf-8") as f:
        meta = json.load(f)
    return joblib.load(MODEL_PATH), meta


def load_model():
    """Load the trained model; a missing/corrupt model is NOT cached so a
    model trained after app start is picked up without a restart."""
    if not os.path.exists(MODEL_PATH):
        return None, None
    try:
        return _load_model_cached()
    except Exception:
        _load_model_cached.cache_clear()
        return None, None


def aqi_category(aqi):
    """Map an AQI value to a category, label, colour and advice key."""
    if aqi <= 50:
        return "Good", "#22c55e"
    if aqi <= 100:
        return "Satisfactory", "#84cc16"
    if aqi <= 150:
        return "Moderate", "#eab308"
    if aqi <= 200:
        return "Poor", "#f97316"
    if aqi <= 300:
        return "Very Poor", "#ef4444"
    return "Severe", "#7f1d1d"


def _to_float(value):
    try:
        if value is None:
            return None
        v = float(value)
        return v if np.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def predict_aqi(pm25, pm10, no2=None, so2=None, co=None, o3=None,
                temperature=None, humidity=None, timestamp=None,
                city=None, horizon_days=1):
    """Forecast AQI `horizon_days` after `timestamp` (default: tomorrow).

    `pm25`/`pm10` are the latest observed readings; missing optional values
    fall back to the training medians stored in the model metadata.
    Returns a dict or None when no trained model is available.
    """
    model, meta = load_model()
    if model is None or meta is None:
        return None

    ts = pd.to_datetime(timestamp, errors="coerce") if timestamp else pd.NaT
    if pd.isna(ts):
        ts = pd.Timestamp.now()
    try:
        horizon = max(1, min(int(horizon_days), 30))
    except (TypeError, ValueError):
        horizon = 1
    target_day = ts.normalize() + pd.Timedelta(days=horizon)

    medians = meta.get("feature_medians", {})
    city_means = meta.get("city_mean_aqi", {})
    global_mean = meta.get("global_mean_aqi", 100.0)

    observed = {
        "pm25": _to_float(pm25), "pm10": _to_float(pm10),
        "no2": _to_float(no2), "so2": _to_float(so2),
        "co": _to_float(co), "o3": _to_float(o3),
        "temperature": _to_float(temperature),
        "humidity": _to_float(humidity),
    }

    row = {}
    for feat in meta["features"]:
        if feat == "city_mean_aqi":
            row[feat] = float(city_means.get(city, global_mean))
        elif feat == "target_dow":
            row[feat] = float(target_day.dayofweek)
        elif feat == "target_month":
            row[feat] = float(target_day.month)
        elif feat == "target_doy":
            row[feat] = float(target_day.dayofyear)
        else:
            row[feat] = observed.get(feat)
            if row[feat] is None:
                row[feat] = medians.get(feat, 0.0)

    X = np.array([[row[f] for f in meta["features"]]], dtype=float)
    aqi = float(model.predict(X)[0])
    aqi = max(0.0, min(500.0, aqi))
    category, color = aqi_category(aqi)
    return {
        "aqi": round(aqi, 1),
        "category": category,
        "color": color,
        "model": meta.get("model_name"),
        "horizon_days": horizon,
        "forecast_for": target_day.strftime("%Y-%m-%d"),
    }
