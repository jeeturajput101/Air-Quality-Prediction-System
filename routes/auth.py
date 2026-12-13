import time
from functools import wraps

from flask import (Blueprint, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from database import db as database

bp = Blueprint("auth", __name__)

# Simple in-memory login throttling: after LOGIN_MAX_FAILURES failed
# attempts from an IP within LOGIN_WINDOW seconds, further attempts are
# blocked for LOGIN_BLOCK seconds.
LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW = 600
LOGIN_BLOCK = 900
_login_failures = {}  # ip -> list of failure timestamps
_login_blocked_until = {}  # ip -> epoch


def _login_blocked(ip):
    until = _login_blocked_until.get(ip, 0)
    if time.time() < until:
        return True
    if until:
        del _login_blocked_until[ip]
    return False


def _record_failure(ip):
    now = time.time()
    fails = [t for t in _login_failures.get(ip, []) if now - t < LOGIN_WINDOW]
    fails.append(now)
    _login_failures[ip] = fails
    if len(fails) >= LOGIN_MAX_FAILURES:
        _login_blocked_until[ip] = now + LOGIN_BLOCK
        _login_failures.pop(ip, None)


def _clear_failures(ip):
    _login_failures.pop(ip, None)
    _login_blocked_until.pop(ip, None)


@bp.before_app_request
def load_logged_in_user():
    g.user = None
    user_id = session.get("user_id")
    if user_id is not None:
        g.user = database.query_db(
            "SELECT * FROM users WHERE id = ?", (user_id,), one=True)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm") or ""

        error = None
        if not username or not email or not password:
            error = "All fields are required."
        elif len(username) < 3 or len(username) > 50:
            error = "Username must be 3-50 characters."
        elif "@" not in email or len(email) > 120:
            error = "Enter a valid email address."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        elif password != confirm:
            error = "Passwords do not match."
        elif database.query_db("SELECT id FROM users WHERE username=? OR email=?",
                               (username, email), one=True):
            error = "Username or email already registered."

        if error is None:
            database.execute_db(
                "INSERT INTO users (username, email, password_hash) VALUES (?,?,?)",
                (username, email, generate_password_hash(password)))
            flash("Account created. Please log in.", "success")
            return redirect(url_for("auth.login"))
        flash(error, "danger")
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip = request.remote_addr or "unknown"
        if _login_blocked(ip):
            flash("Too many failed attempts. Try again later.", "danger")
            return render_template("login.html")

        identifier = (request.form.get("identifier") or "").strip()
        password = request.form.get("password") or ""
        user = database.query_db(
            "SELECT * FROM users WHERE username=? OR email=?",
            (identifier, identifier), one=True)
        if user is None or not check_password_hash(user["password_hash"], password):
            _record_failure(ip)
            flash("Invalid credentials.", "danger")
        else:
            _clear_failures(ip)
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard.index"))
    return render_template("login.html")


@bp.route("/recommendations")
@login_required
def recommendations():
    from services.aqi_service import AQI_BANDS, recommendations as recs_for
    rows = [{"lo": lo, "hi": hi, "name": name, "color": color,
             "desc": desc, "tips": recs_for(name)}
            for lo, hi, name, color, desc in AQI_BANDS]
    return render_template("recommendations.html", rows=rows)


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))
