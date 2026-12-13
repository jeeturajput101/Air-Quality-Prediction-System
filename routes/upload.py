import os

import pandas as pd
from flask import (Blueprint, flash, g, redirect, render_template, request,
                   send_from_directory, url_for)

from database import db as database
from routes.auth import login_required
from services.dataset_service import save_uploaded_dataset, validate_upload

bp = Blueprint("upload", __name__, url_prefix="/upload")


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        file = request.files.get("dataset")
        if not file or not file.filename:
            flash("Please choose a CSV file.", "danger")
            return redirect(request.url)
        df, error = validate_upload(file)
        if error:
            flash(error, "danger")
            return redirect(request.url)
        did, path = save_uploaded_dataset(g.user["id"], file, df)
        flash(f"Dataset '{file.filename}' uploaded successfully "
              f"({len(df)} rows, {len(df.columns)} columns).", "success")
        return redirect(url_for("upload.preview", dataset_id=did))

    datasets = database.query_db(
        "SELECT * FROM uploaded_datasets WHERE user_id=? ORDER BY id DESC",
        (g.user["id"],))
    return render_template("upload.html", datasets=datasets)


@bp.route("/preview/<int:dataset_id>")
@login_required
def preview(dataset_id):
    ds = database.query_db(
        "SELECT * FROM uploaded_datasets WHERE id=? AND user_id=?",
        (dataset_id, g.user["id"]), one=True)
    if ds is None:
        flash("Dataset not found.", "danger")
        return redirect(url_for("upload.index"))
    try:
        df = pd.read_csv(ds["filepath"])
    except Exception as e:
        flash(f"Could not read file: {e}", "danger")
        return redirect(url_for("upload.index"))
    stats = {c: {"mean": round(float(df[c].mean()), 2),
                 "min": round(float(df[c].min()), 2),
                 "max": round(float(df[c].max()), 2)}
             for c in df.select_dtypes("number").columns[:8]}
    return render_template(
        "upload_preview.html",
        ds=ds, preview=df.head(10).to_dict(orient="records"),
        columns=list(df.columns), stats=stats, shape=df.shape)


@bp.route("/download/<int:dataset_id>")
@login_required
def download(dataset_id):
    ds = database.query_db(
        "SELECT * FROM uploaded_datasets WHERE id=? AND user_id=?",
        (dataset_id, g.user["id"]), one=True)
    if ds is None:
        flash("Dataset not found.", "danger")
        return redirect(url_for("upload.index"))
    return send_from_directory(
        os.path.dirname(ds["filepath"]), os.path.basename(ds["filepath"]),
        as_attachment=True, download_name=ds["filename"])
