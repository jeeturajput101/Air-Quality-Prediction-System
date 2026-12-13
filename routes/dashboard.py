from flask import Blueprint, render_template, request

from routes.auth import login_required
from services.dataset_service import available_cities, daily_series, dataset_stats, get_main_df
from services.aqi_service import categorize, recommendations
from services.live_data_service import get_live_snapshot

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@bp.route("/")
@login_required
def index():
    df = get_main_df()
    latest = df.iloc[-1] if len(df) else None
    aqi = float(latest["aqi"]) if latest is not None else None
    category, color, desc = categorize(aqi) if aqi is not None else ("N/A", "#64748b", "")
    recs = recommendations(category) if aqi is not None else []

    # Chart data (sampled for performance).
    series = daily_series().tail(90)
    trend_labels = [str(d) for d in series.get("date", [])]
    trend_values = [round(float(v), 1) for v in series.get("aqi", [])]
    pollutants = ["pm25", "pm10", "no2", "so2", "co", "o3"]
    pollutant_means = {
        p: round(float(df[p].mean()), 2) for p in pollutants if p in df.columns
    }

    city_means = {}
    if "city" in df.columns:
        city_means = (df.groupby("city")["aqi"].mean()
                      .round(1).sort_values(ascending=False).to_dict())

    # Real-time snapshot for the requested city (defaults to first city).
    cities = available_cities()
    live_city = request.args.get("city")
    if live_city not in cities:
        live_city = cities[0] if cities else None
    live = get_live_snapshot(live_city)

    return render_template(
        "dashboard.html",
        latest=latest, aqi=aqi, category=category, color=color,
        desc=desc, recs=recs, cities=cities, live=live, live_city=live_city,
        trend_labels=trend_labels, trend_values=trend_values,
        pollutant_means=pollutant_means, city_means=city_means,
        stats=dataset_stats(df),
    )
