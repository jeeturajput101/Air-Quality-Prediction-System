from flask import (Blueprint, flash, g, jsonify, render_template, request)

from models.predict import predict_aqi, load_model
from routes.auth import login_required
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
    if "city" in df.columns and city in set(df["city"].unique()):
        df = df[df["city"] == city]
    latest = df.iloc[-1]

    values = {p: float(latest[p]) for p in
              ["pm25", "pm10", "no2", "so2", "co", "o3"] if p in df.columns}
    for w in ["temperature", "humidity"]:
        if w in df.columns and not _isna(latest[w]):
            values[w] = float(latest[w])

    live = live_values(city) if city in set(available_cities()) else None
    if live:
        values.update(live)

    results = []
    for h in range(1, horizon + 1):
        r = run_prediction(g.user["id"], city, values,
                           horizon=f"+{h}d")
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


@bp.route("/api/predict", methods=["POST"])
@login_required
def api_predict():
    """JSON endpoint: predict AQI from explicit pollutant inputs."""
    data = request.get_json(force=True, silent=True) or {}
    try:
        result = predict_aqi(
            pm25=float(data["pm25"]), pm10=float(data["pm10"]),
            no2=float(data.get("no2", 0)), so2=float(data.get("so2", 0)),
            co=float(data.get("co", 0)), o3=float(data.get("o3", 0)),
            temperature=data.get("temperature"),
            humidity=data.get("humidity"),
            timestamp=data.get("timestamp"),
        )
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Invalid input values."}), 400
    if result is None:
        return jsonify({"error": "Model not available."}), 503
    return jsonify(result)
