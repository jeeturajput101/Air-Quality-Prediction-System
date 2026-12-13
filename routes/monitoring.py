from flask import Blueprint, jsonify, render_template, request

from routes.auth import login_required
from routes.throttle import rate_limit
from services.dataset_service import available_cities, city_df, daily_series
from services.live_data_service import get_live_snapshot

bp = Blueprint("monitoring", __name__, url_prefix="/monitoring")


@bp.route("/")
@login_required
def index():
    city = request.args.get("city")
    cities = available_cities()
    if city not in cities:
        city = cities[0] if cities else None
    df = city_df(city)
    latest = df.iloc[-1] if len(df) else None
    series = daily_series(df).tail(120)
    pollutants = ["pm25", "pm10", "no2", "so2", "co", "o3"]
    pollutant_labels = []
    pollutant_values = []
    for p in pollutants:
        if p in df.columns:
            pollutant_labels.append(p.upper())
            pollutant_values.append(round(float(df[p].tail(30).mean()), 2))
    return render_template(
        "monitoring.html",
        cities=cities, city=city, latest=latest,
        live=get_live_snapshot(city),
        trend_labels=[str(d) for d in series.get("date", [])],
        trend_values=[round(float(v), 1) for v in series.get("aqi", [])],
        pollutant_labels=pollutant_labels,
        pollutant_values=pollutant_values,
        n_records=len(df),
    )


@bp.route("/api/live")
@login_required
@rate_limit(60, 60)
def api_live():
    """JSON endpoint for the current real-time snapshot of a city."""
    cities = available_cities()
    city = request.args.get("city")
    if city not in cities:
        city = cities[0] if cities else None
    snap = get_live_snapshot(city)
    if snap is None:
        return jsonify({"available": False, "city": city})
    return jsonify(snap)
