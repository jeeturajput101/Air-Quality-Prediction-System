"""Prediction service: wraps the trained model and stores history."""

import json

from database import db as database
from models.predict import predict_aqi


def run_prediction(user_id, city, values, horizon="next_day",
                   timestamp=None, horizon_days=1):
    """Forecast AQI `horizon_days` ahead and record it in history."""
    result = predict_aqi(
        pm25=values.get("pm25"), pm10=values.get("pm10"),
        no2=values.get("no2"), so2=values.get("so2"),
        co=values.get("co"), o3=values.get("o3"),
        temperature=values.get("temperature"),
        humidity=values.get("humidity"),
        timestamp=timestamp, city=city, horizon_days=horizon_days,
    )
    if result is None:
        return None
    database.execute_db(
        """INSERT INTO prediction_history
           (user_id, city, input_json, predicted_aqi, category, horizon, model_name)
           VALUES (?,?,?,?,?,?,?)""",
        (user_id, city, json.dumps(values),
         result["aqi"], result["category"], horizon, result["model"]))
    return result


def recent_predictions(user_id, limit=10):
    return database.query_db(
        """SELECT * FROM prediction_history
           WHERE user_id=? ORDER BY id DESC LIMIT ?""",
        (user_id, limit))


def all_predictions(user_id):
    return database.query_db(
        "SELECT * FROM prediction_history WHERE user_id=? ORDER BY id",
        (user_id,))
