"""Report generation: CSV exports and PDF summaries via ReportLab."""

import csv
import io
import os

from flask import current_app

from database import db as database
from services.dataset_service import get_main_df, daily_series


def _report_path(user_id, kind, ext):
    report_dir = current_app.config["REPORT_DIR"]
    os.makedirs(report_dir, exist_ok=True)
    return os.path.join(report_dir, f"{kind}_{user_id}_{int(__import__('time').time())}.{ext}")


def export_pollution_csv(user_id, period="daily"):
    """Write a CSV report of daily/period pollution stats."""
    df = daily_series()
    path = _report_path(user_id, f"pollution_{period}", "csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        cols = [c for c in ["date", "aqi", "pm25", "pm10", "no2", "so2",
                            "co", "o3"] if c in df.columns]
        writer.writerow(cols)
        for _, row in df.iterrows():
            writer.writerow([row.get(c) for c in cols])
    _record(user_id, f"pollution_{period}", period, path)
    return path


def export_predictions_csv(user_id):
    rows = database.query_db(
        "SELECT * FROM prediction_history WHERE user_id=? ORDER BY id",
        (user_id,))
    path = _report_path(user_id, "predictions", "csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "city", "input_json", "predicted_aqi",
                         "category", "horizon", "model_name", "created_at"])
        for r in rows:
            writer.writerow([r["id"], r["city"], r["input_json"],
                             r["predicted_aqi"], r["category"],
                             r["horizon"], r["model_name"], r["created_at"]])
    _record(user_id, "predictions", "all", path)
    return path


def export_summary_pdf(user_id, period="monthly"):
    """Generate a simple PDF summary report with ReportLab."""
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors

    df = daily_series()
    stats = df.describe().round(2) if not df.empty else None
    path = _report_path(user_id, f"summary_{period}", "pdf")
    doc = SimpleDocTemplate(path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("AirSense AI - Pollution Analysis Report", styles["Title"]),
        Paragraph(f"Period: {period} | Generated for user #{user_id}",
                  styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Daily AQI & Pollutant Statistics", styles["Heading2"]),
    ]
    if stats is not None:
        data = [["stat"] + list(stats.columns)]
        for idx, row in stats.iterrows():
            data.append([idx] + [str(v) for v in row.tolist()])
        story.append(Table(data, repeatRows=1))
        story.append(Spacer(1, 12))
    story.append(Paragraph(
        "Note: values are computed from the historical sample dataset "
        "bundled with the application. Health guidance is general "
        "educational information, not medical advice.", styles["Italic"]))
    doc.build(story)
    _record(user_id, f"summary_{period}", period, path)
    return path


def _record(user_id, report_type, period, filepath):
    database.execute_db(
        "INSERT INTO reports (user_id, report_type, period, filepath) VALUES (?,?,?,?)",
        (user_id, report_type, period, filepath))


def user_reports(user_id):
    return database.query_db(
        "SELECT * FROM reports WHERE user_id=? ORDER BY id DESC", (user_id,))
