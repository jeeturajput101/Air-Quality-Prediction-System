import os

from flask import (Blueprint, flash, g, redirect, render_template,
                   request, send_from_directory, url_for)

from routes.auth import login_required
from routes.throttle import rate_limit
from services.report_service import (export_pollution_csv,
                                     export_predictions_csv,
                                     export_summary_pdf, user_reports)

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.route("/")
@login_required
def index():
    return render_template("reports.html", reports=user_reports(g.user["id"]))


@bp.route("/generate", methods=["POST"])
@login_required
@rate_limit(10, 3600)
def generate():
    kind = request.form.get("kind")
    try:
        if kind == "pollution_csv":
            path = export_pollution_csv(g.user["id"])
        elif kind == "predictions_csv":
            path = export_predictions_csv(g.user["id"])
        elif kind == "summary_pdf":
            path = export_summary_pdf(g.user["id"])
        else:
            flash("Unknown report type.", "danger")
            return redirect(url_for("reports.index"))
        flash("Report generated successfully.", "success")
    except Exception as e:
        flash(f"Report generation failed: {e}", "danger")
    return redirect(url_for("reports.index"))


@bp.route("/download/<int:report_id>")
@login_required
def download(report_id):
    from database import db as database  # local import to avoid circulars
    r = database.query_db(
        "SELECT * FROM reports WHERE id=? AND user_id=?",
        (report_id, g.user["id"]), one=True)
    if r is None or not os.path.exists(r["filepath"]):
        flash("Report not found.", "danger")
        return redirect(url_for("reports.index"))
    return send_from_directory(
        os.path.dirname(r["filepath"]), os.path.basename(r["filepath"]),
        as_attachment=True)
