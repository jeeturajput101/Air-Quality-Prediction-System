from flask import (Blueprint, flash, g, jsonify, redirect, render_template,
                   request, url_for)

from models.predict import predict_aqi, load_model
from routes.auth import login_required
from routes.throttle import rate_limit
from services.dataset_service import available_cities, get_main_df
from services.live_data_service import live_values
from services.prediction_service import run_prediction, recent_predictions

bp = Blueprint("prediction", __name__, url_prefix="/prediction")


def _model_ready():
    model, meta = load_model()
    return model is not None


@bp.route("/")
@login_required
def index():
    return render_template(
        "prediction.html",
        cities=available_cities(),
        model_ready=_model_ready(),
        history=recent_predictions(g.user["id"], 10),
    )


@bp.route("/forecast", methods=["POST"])
@login_required
def forecast():
    """Predict AQI for horizon days ahead using current readings + model.

    Uses the live Open-Meteo snapshot when available; otherwise falls back
    to the most recent historical observation for the city.
    """
    try:
        horizon = max(1, min(int(request.form.get("horizon", 1)), 7))
    except (TypeError, ValueError):
        horizon = 1
    city = request.form.get("city") or "Default Station"
    df = get_main_df()
    values = {}

    # Historical fallback: latest observation for THIS city only. Using the
    # dataset's last row for an unknown city would leak another city's data.
    if "city" in df.columns and city in set(df["city"].unique()):
        latest = df[df["city"] == city].iloc[-1]
        values = {p: float(latest[p]) for p in
                  ["pm25", "pm10", "no2", "so2", "co", "o3"]
                  if p in df.columns and not _isna(latest[p])}
        for w in ["temperature", "humidity"]:
            if w in df.columns and not _isna(latest[w]):
                values[w] = float(latest[w])

    # Prefer live Open-Meteo readings when available for this city.
    live = live_values(city) if city in set(available_cities()) else None
    if live:
        values.update(live)

    if values.get("pm25") is None or values.get("pm10") is None:
        flash("No recent readings available for this city. Try another city "
              "or upload a dataset first.", "danger")
        return redirect(url_for("prediction.index"))

    results = []
    for h in range(1, horizon + 1):
        r = run_prediction(g.user["id"], city, values,
                           horizon=f"+{h}d", horizon_days=h)
        if r:
            results.append(r)
    if not results:
        flash("Model not trained yet. Run `python -m models.train_model` first.", "danger")
        return redirect(url_for("prediction.index"))
    return render_template(
        "prediction.html",
        cities=available_cities(), model_ready=True,
        history=recent_predictions(g.user["id"], 10),
        forecast_results=results, forecast_city=city,
        inputs=values,
    )


def _isna(v):
    try:
        return v != v
    except Exception:
        return False


# Plausible input ranges used to reject garbage API payloads.
_INPUT_RANGES = {
    "pm25": (0, 1000), "pm10": (0, 2000), "no2": (0, 1000),
    "so2": (0, 1000), "co": (0, 50), "o3": (0, 1000),
    "temperature": (-60, 70), "humidity": (0, 100),
}


def _num(data, name, required=False):
    """Extract a finite float within range; None if absent & optional."""
    if name not in data or data[name] is None:
        if required:
            raise ValueError(name)
        return None
    try:
        v = float(data[name])
    except (TypeError, ValueError):
        raise ValueError(name)
    if not (v == v and abs(v) != float("inf")):
        raise ValueError(name)
    lo, hi = _INPUT_RANGES.get(name, (-1e9, 1e9))
    if not (lo <= v <= hi):
        raise ValueError(name)
    return v


@bp.route("/api/predict", methods=["POST"])
@login_required
@rate_limit(30, 60)
def api_predict():
    """JSON endpoint: forecast AQI `horizon_days` ahead for a city.

    Latest pollutant/weather readings describe "today"; the model predicts
    the AQI for the target day using its calendar features and the city's
    historical baseline.
    """
    data = request.get_json(force=True, silent=True) or {}
    try:
        values = {name: _num(data, name, required=name in ("pm25", "pm10"))
                  for name in _INPUT_RANGES}
        horizon_days = int(data.get("horizon_days", 1))
        horizon_days = max(1, min(horizon_days, 30))
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Invalid input values."}), 400

    city = str(data.get("city") or "").strip()[:100] or None
    result = predict_aqi(
        pm25=values["pm25"], pm10=values["pm10"],
        no2=values["no2"], so2=values["so2"],
        co=values["co"], o3=values["o3"],
        temperature=values["temperature"],
        humidity=values["humidity"],
        timestamp=data.get("timestamp"),
        city=city, horizon_days=horizon_days,
    )
    if result is None:
        return jsonify({"error": "Model not available."}), 503
    return jsonify(result)
