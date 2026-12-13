"""Load the trained model and produce AQI predictions.

The forecasting contract: predict AQI at time t from pollutant/weather
readings *at time t* plus calendar features. No future pollutant values
are used as inputs.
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
def load_model():
    if not os.path.exists(MODEL_PATH):
        return None, None
    with open(META_PATH, encoding="utf-8") as f:
        meta = json.load(f)
    return joblib.load(MODEL_PATH), meta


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


def predict_aqi(pm25, pm10, no2, so2, co, o3,
                temperature=None, humidity=None,
                timestamp=None):
    """Predict AQI for a single observation. Returns dict or None."""
    model, meta = load_model()
    if model is None or meta is None:
        return None

    ts = pd.to_datetime(timestamp, errors="coerce") if timestamp else pd.Timestamp.now()
    row = {
        "pm25": pm25, "pm10": pm10, "no2": no2, "so2": so2,
        "co": co, "o3": o3,
        "temperature": temperature, "humidity": humidity,
        "hour": ts.hour, "day_of_week": ts.day_of_week,
        "month": ts.month, "day_of_year": ts.day_of_year,
    }
    feats = meta["features"]
    X = np.array([[row.get(f, np.nan) for f in feats]], dtype=float)
    # Fill any missing optional feature with training median (0-safe).
    X = np.nan_to_num(X, nan=0.0)
    aqi = float(model.predict(X)[0])
    aqi = max(0.0, min(500.0, aqi))
    category, color = aqi_category(aqi)
    return {
        "aqi": round(aqi, 1),
        "category": category,
        "color": color,
        "model": meta.get("model_name"),
    }
