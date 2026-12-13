"""Schema constants and CSV column validation for the dataset pipeline."""

# Required pollutant columns (case-insensitive match supported).
POLLUTANT_COLUMNS = ["pm25", "pm10", "no2", "so2", "co", "o3"]

# Optional columns used as model features when present.
OPTIONAL_COLUMNS = ["temperature", "humidity", "city", "date", "timestamp"]

# Canonical aliases accepted in uploaded CSV files.
COLUMN_ALIASES = {
    "pm2.5": "pm25", "pm2_5": "pm25", "pm25": "pm25",
    "pm10": "pm10", "pm 10": "pm10",
    "no2": "no2", "no_2": "no2",
    "so2": "so2", "so_2": "so2",
    "co": "co", "carbon_monoxide": "co",
    "o3": "o3", "ozone": "o3",
    "temperature": "temperature", "temp": "temperature",
    "humidity": "humidity",
    "city": "city", "location": "city",
    "date": "date", "timestamp": "timestamp", "datetime": "timestamp",
}


def normalize_columns(df_columns):
    """Map raw CSV column names to canonical names. Returns a dict."""
    mapping = {}
    for col in df_columns:
        key = str(col).strip().lower()
        canonical = COLUMN_ALIASES.get(key)
        if canonical and canonical not in mapping.values():
            mapping[col] = canonical
    return mapping


def missing_required(df):
    """Return list of required pollutant columns absent from the DataFrame."""
    cols = {str(c).strip().lower() for c in df.columns}
    canonical = set()
    for c in cols:
        if c in COLUMN_ALIASES.values():
            canonical.add(c)
    return [p for p in POLLUTANT_COLUMNS if p not in canonical]
