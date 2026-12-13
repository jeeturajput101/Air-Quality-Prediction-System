"""Real-time air quality data via the Open-Meteo Air Quality API.

Open-Meteo is free and requires no API key. Results are cached briefly so
pages stay fast and we stay within fair-use limits. When the API is
unreachable or a city cannot be resolved, callers fall back to the
historical dataset.
"""

import time

import requests

from services.aqi_service import categorize, compute_aqi

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

CURRENT_VARS = ("pm10,pm2_5,nitrogen_dioxide,sulphur_dioxide,"
                "carbon_monoxide,ozone,us_aqi")
WEATHER_VARS = "temperature_2m,relative_humidity_2m"

CACHE_TTL = 15 * 60  # seconds
REQUEST_TIMEOUT = 10

_geo_cache = {}
_snapshot_cache = {}


def _get_json(url, params):
    resp = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def _coordinates(city):
    """Resolve a city name to (lat, lon) via Open-Meteo geocoding."""
    if city in _geo_cache:
        return _geo_cache[city]
    data = _get_json(GEOCODING_URL, {"name": city, "count": 1,
                                     "language": "en", "format": "json"})
    results = data.get("results") or []
    coords = None
    if results:
        r = results[0]
        coords = (float(r["latitude"]), float(r["longitude"]))
    _geo_cache[city] = coords
    return coords


def _fetch_current(coords):
    lat, lon = coords
    aq = _get_json(AIR_QUALITY_URL, {
        "latitude": lat, "longitude": lon, "current": CURRENT_VARS,
    }).get("current", {})
    wx = _get_json(FORECAST_URL, {
        "latitude": lat, "longitude": lon, "current": WEATHER_VARS,
    }).get("current", {})
    return aq, wx


def _rounded(value, digits=2):
    return round(float(value), digits) if value is not None else None


def get_live_snapshot(city):
    """Return current conditions for `city` as a dict, or None on failure."""
    if not city:
        return None
    cached = _snapshot_cache.get(city)
    if cached and time.time() - cached[0] < CACHE_TTL:
        return cached[1]

    try:
        coords = _coordinates(city)
        if coords is None:
            return None
        aq, wx = _fetch_current(coords)
    except (requests.RequestException, KeyError, ValueError, TypeError):
        return None

    pm25, pm10 = aq.get("pm2_5"), aq.get("pm10")
    if pm25 is None or pm10 is None:
        return None

    us_aqi = aq.get("us_aqi")
    aqi = (float(us_aqi) if us_aqi is not None
           else compute_aqi(float(pm25), float(pm10)))
    category, color, desc = categorize(aqi)

    # Open-Meteo reports CO in µg/m³; the model/dataset use ~ppm scale.
    co_ugm3 = aq.get("carbon_monoxide")

    snap = {
        "city": city,
        "available": True,
        "source": "Open-Meteo Air Quality API",
        "fetched_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
        "aqi": round(aqi, 1),
        "category": category,
        "color": color,
        "desc": desc,
        "pollutants": {
            "pm25": _rounded(pm25, 1),
            "pm10": _rounded(pm10, 1),
            "no2": _rounded(aq.get("nitrogen_dioxide"), 1),
            "so2": _rounded(aq.get("sulphur_dioxide"), 1),
            "co": _rounded(co_ugm3 / 1145.0, 3) if co_ugm3 is not None else None,
            "o3": _rounded(aq.get("ozone"), 1),
        },
        "temperature": _rounded(wx.get("temperature_2m"), 1),
        "humidity": _rounded(wx.get("relative_humidity_2m"), 1),
    }
    _snapshot_cache[city] = (time.time(), snap)
    return snap


def live_values(city):
    """Pollutant/weather dict usable as model inputs, or None."""
    snap = get_live_snapshot(city)
    if not snap:
        return None
    values = {k: v for k, v in snap["pollutants"].items() if v is not None}
    for w in ("temperature", "humidity"):
        if snap.get(w) is not None:
            values[w] = snap[w]
    return values
