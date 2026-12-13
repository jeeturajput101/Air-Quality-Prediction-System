from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import db as database
from routes.auth import login_required
from services.prediction_service import all_predictions

bp = Blueprint("profile", __name__, url_prefix="/profile")


@bp.route("/")
@login_required
def index():
    preds = all_predictions(g.user["id"])
    return render_template("profile.html", user=g.user, predictions=preds)


@bp.route("/update", methods=["POST"])
@login_required
def update():
    email = (request.form.get("email") or "").strip()
    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""

    if "@" not in email:
        flash("Enter a valid email address.", "danger")
        return redirect(url_for("profile.index"))

    user = database.query_db("SELECT * FROM users WHERE id=?", (g.user["id"],), one=True)
    if new_pw:
        if len(new_pw) < 8:
            flash("New password must be at least 8 characters.", "danger")
            return redirect(url_for("profile.index"))
        if not check_password_hash(user["password_hash"], current_pw):
            flash("Current password is incorrect.", "danger")
            return redirect(url_for("profile.index"))
        database.execute_db(
            "UPDATE users SET email=?, password_hash=? WHERE id=?",
            (email, generate_password_hash(new_pw), g.user["id"]))
        flash("Profile updated.", "success")
    else:
        database.execute_db("UPDATE users SET email=? WHERE id=?",
                            (email, g.user["id"]))
        flash("Email updated.", "success")
    return redirect(url_for("profile.index"))
