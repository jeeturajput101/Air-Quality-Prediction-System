from flask import Blueprint, render_template, request

from routes.auth import login_required
from services.dataset_service import available_cities, city_df, daily_series, dataset_stats, get_main_df
from services.aqi_service import categorize

bp = Blueprint("analysis", __name__, url_prefix="/analysis")


@bp.route("/")
@login_required
def index():
    city = request.args.get("city")
    cities = available_cities()
    if city not in cities:
        city = cities[0] if cities else None
    df = city_df(city) if city else get_main_df()

    daily = daily_series(df)
    pollutants = ["pm25", "pm10", "no2", "so2", "co", "o3"]
    pollutant_series = {
        p: [round(float(v), 2) for v in daily[p]]
        for p in pollutants if p in daily.columns
    }

    # High pollution days: AQI above the 75th percentile.
    high_days = []
    if "aqi" in daily.columns and len(daily):
        thresh = daily["aqi"].quantile(0.75)
        top = daily.nlargest(10, "aqi")
        high_days = [{"date": str(r["date"]), "aqi": round(float(r["aqi"]), 1)}
                     for _, r in top.iterrows()]

    # Category distribution.
    dist = {}
    if "aqi" in df.columns and len(df):
        for v in df["aqi"]:
            cat, _, _ = categorize(v)
            dist[cat] = dist.get(cat, 0) + 1

    return render_template(
        "analysis.html",
        cities=cities, city=city,
        labels=[str(d) for d in daily.get("date", [])],
        aqi=[round(float(v), 1) for v in daily.get("aqi", [])],
        pollutant_series=pollutant_series,
        high_days=high_days, dist=dist, stats=dataset_stats(df),
    )
