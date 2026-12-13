"""Dataset access helpers: load, validate, aggregate the sample dataset."""

import os
import time

import pandas as pd
from flask import current_app

from database import db as database
from database.schema import normalize_columns, missing_required
from models.preprocessing import BASE_DATASET, compute_aqi, clean, load_dataset

CACHE = {}


def get_main_df():
    """Load and clean the bundled sample dataset (cached per process)."""
    if "df" not in CACHE:
        df = load_dataset(BASE_DATASET)
        df = clean(df)
        df["aqi"] = compute_aqi(df)
        CACHE["df"] = df
    return CACHE["df"]


def available_cities():
    df = get_main_df()
    if "city" in df.columns:
        return sorted(df["city"].dropna().unique().tolist())
    return ["Default Station"]


def city_df(city):
    df = get_main_df()
    if "city" in df.columns and city:
        return df[df["city"] == city].copy()
    return df.copy()


def dataset_stats(df=None):
    df = df if df is not None else get_main_df()
    stats = {}
    for col in ["pm25", "pm10", "no2", "so2", "co", "o3", "aqi"]:
        if col in df.columns:
            s = df[col].dropna()
            stats[col] = {
                "mean": round(float(s.mean()), 2),
                "min": round(float(s.min()), 2),
                "max": round(float(s.max()), 2),
            }
    return stats


def daily_series(df=None):
    """Return per-day mean AQI/pollutants for trend charts."""
    df = df if df is not None else get_main_df()
    out = df.copy()
    if "timestamp" in out.columns:
        out["date"] = pd.to_datetime(out["timestamp"], errors="coerce").dt.date
    elif "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], errors="coerce").dt.date
    else:
        out["date"] = range(len(out))
    agg = out.groupby("date", as_index=False)[
        [c for c in ["aqi", "pm25", "pm10", "no2", "so2", "co", "o3"]
         if c in out.columns]
    ].mean()
    return agg


def validate_upload(file_storage):
    """Validate an uploaded CSV. Returns (df, error)."""
    filename = file_storage.filename or ""
    if not filename.lower().endswith(".csv"):
        return None, "Only .csv files are allowed."
    try:
        df = pd.read_csv(file_storage.stream)
    except Exception as e:
        return None, f"Could not read CSV: {e}"
    if df.empty:
        return None, "The uploaded file is empty."
    df.columns = [str(c).strip() for c in df.columns]
    mapping = normalize_columns(df.columns)
    df = df.rename(columns=mapping)
    missing = missing_required(df)
    if missing:
        return None, ("Missing required pollutant columns: "
                      + ", ".join(missing)
                      + ". Required: pm25, pm10, no2, so2, co, o3")
    # Coerce pollutant/weather columns to numeric and require usable PM
    # values, otherwise downstream AQI computation would fail.
    for col in ["pm25", "pm10", "no2", "so2", "co", "o3",
                "temperature", "humidity"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["pm25", "pm10"])
    if df.empty:
        return None, "No rows contain valid pm25/pm10 values."
    return df, None


def save_uploaded_dataset(user_id, file_storage, df):
    """Persist uploaded CSV to disk and record metadata in SQLite."""
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = os.path.basename(file_storage.filename).replace(" ", "_")
    # Timestamp suffix prevents same-name re-uploads from overwriting the
    # file that earlier DB rows still point to.
    filepath = os.path.join(
        upload_dir, f"{user_id}_{int(time.time())}_{safe_name}")
    file_storage.stream.seek(0)
    file_storage.save(filepath)
    did = database.execute_db(
        """INSERT INTO uploaded_datasets
           (user_id, filename, filepath, num_rows, num_cols, columns)
           VALUES (?,?,?,?,?,?)""",
        (user_id, safe_name, filepath, len(df), len(df.columns),
         ",".join(df.columns)))

    # Persist the rows into pollution_records so uploaded data is queryable
    # (previously the table stayed empty and only the CSV was kept).
    aqi_vals = compute_aqi(df)
    ts_col = ("timestamp" if "timestamp" in df.columns
              else "date" if "date" in df.columns else None)
    pollutant_cols = ["pm25", "pm10", "no2", "so2", "co", "o3",
                      "temperature", "humidity"]
    rows = []
    for rec, aqi in zip(df.to_dict("records"), aqi_vals):
        ts = rec.get(ts_col) if ts_col else None
        rows.append((
            did, rec.get("city"), None if ts is None or ts != ts else str(ts),
            *[rec.get(c) for c in pollutant_cols], float(aqi)))
    if rows:
        database.execute_many_db(
            """INSERT INTO pollution_records
               (dataset_id, city, timestamp, pm25, pm10, no2, so2, co, o3,
                temperature, humidity, aqi)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            rows)
    return did, filepath
