"""AQI calculation, categorisation and health recommendations."""

import numpy as np

# AQI categories (Indian/US-EPA style bands used for display).
AQI_BANDS = [
    (0, 50, "Good", "#22c55e",
     "Air quality is satisfactory and poses little or no risk."),
    (51, 100, "Satisfactory", "#84cc16",
     "Air quality is acceptable; sensitive individuals should monitor symptoms."),
    (101, 150, "Moderate", "#eab308",
     "Air quality is acceptable; people with respiratory sensitivity should take precautions."),
    (151, 200, "Poor", "#f97316",
     "Breathing may cause discomfort; reduce prolonged outdoor exposure."),
    (201, 300, "Very Poor", "#ef4444",
     "Avoid strenuous outdoor activities; wear a mask outdoors."),
    (301, 500, "Severe", "#7f1d1d",
     "Follow local public health advisories and minimize outdoor exposure."),
]


def categorize(aqi):
    """Return (category, color, description) for an AQI value."""
    aqi = float(aqi)
    for lo, hi, name, color, desc in AQI_BANDS:
        if lo <= aqi <= hi:
            return name, color, desc
    return "Severe", "#7f1d1d", AQI_BANDS[-1][4]


def pollutant_sub_index(value, breaks, aqi_vals):
    return float(np.interp(max(value, 0), breaks, aqi_vals,
                           left=aqi_vals[0], right=aqi_vals[-1]))


def compute_aqi(pm25, pm10):
    """Compute AQI from PM2.5 and PM10 (µg/m³), returns the dominant index."""
    a25 = pollutant_sub_index(
        pm25, [0, 12.0, 35.4, 55.4, 150.4, 250.4, 500.5],
        [0, 50, 100, 150, 200, 300, 500])
    a10 = pollutant_sub_index(
        pm10, [0, 54, 154, 254, 354, 424, 604, 1004],
        [0, 50, 100, 150, 200, 300, 400, 500])
    return max(a25, a10)


def recommendations(category):
    """General educational health guidance for an AQI category."""
    texts = {
        "Good": [
            "Air quality is satisfactory — no health precautions needed.",
            "Ideal conditions for outdoor exercise and activities.",
        ],
        "Satisfactory": [
            "Sensitive individuals should monitor for unusual symptoms.",
            "Most people can continue normal outdoor activities.",
        ],
        "Moderate": [
            "People with asthma or respiratory conditions should limit prolonged exertion.",
            "Consider shorter outdoor workouts during peak pollution hours.",
        ],
        "Poor": [
            "Reduce prolonged or heavy outdoor exertion.",
            "Keep windows closed if you smell smoke or haze.",
        ],
        "Very Poor": [
            "Avoid strenuous outdoor activities.",
            "Wear an N95/KN95 mask when outdoors if possible.",
        ],
        "Severe": [
            "Minimize all outdoor exposure.",
            "Follow local public health advisories.",
            "Use air purifiers indoors and keep windows sealed.",
        ],
    }
    return texts.get(category, texts["Moderate"])


def overall_status(aqi):
    name, color, _ = categorize(aqi)
    return name, color
