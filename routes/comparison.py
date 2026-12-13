from flask import Blueprint, render_template

from routes.auth import login_required
from services.dataset_service import get_main_df

bp = Blueprint("comparison", __name__, url_prefix="/comparison")


@bp.route("/")
@login_required
def index():
    df = get_main_df()
    pollutants = ["pm25", "pm10", "no2", "so2", "co", "o3"]

    cities = []
    if "city" in df.columns:
        cities = sorted(df["city"].dropna().unique().tolist())
    else:
        cities = ["Default Station"]

    # Mean AQI & pollutants per city.
    rows = []
    grouped = df.groupby("city") if "city" in df.columns else [("Default Station", df)]
    for city, gdf in grouped:
        row = {"city": city, "aqi": round(float(gdf["aqi"].mean()), 1),
               "records": len(gdf)}
        for p in pollutants:
            row[p] = round(float(gdf[p].mean()), 2) if p in gdf.columns else None
        rows.append(row)
    rows.sort(key=lambda r: r["aqi"], reverse=True)

    return render_template(
        "comparison.html",
        cities=cities, rows=rows,
        pollutant_labels=[p.upper() for p in pollutants],
        city_aqi={r["city"]: r["aqi"] for r in rows},
        city_pollutants={r["city"]: {p: r[p] for p in pollutants} for r in rows},
    )
