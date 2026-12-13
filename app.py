import os

from flask import Flask, render_template

from config import Config
from database.db import close_db, init_db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure runtime directories exist.
    for key in ("UPLOAD_FOLDER", "MODEL_DIR", "REPORT_DIR"):
        os.makedirs(app.config[key], exist_ok=True)

    # SQLite database path (defaults to instance/air_quality.db).
    app.config.setdefault(
        "DATABASE_PATH",
        os.path.join(app.root_path, "instance", "air_quality.db"),
    )
    os.makedirs(os.path.dirname(app.config["DATABASE_PATH"]), exist_ok=True)

    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    # Register blueprints.
    from routes import (analysis, auth, comparison, dashboard, monitoring,
                        prediction, profile, reports, upload)
    for bp in (auth.bp, dashboard.bp, prediction.bp, monitoring.bp,
               analysis.bp, comparison.bp, upload.bp, reports.bp,
               profile.bp):
        app.register_blueprint(bp)

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()")
        # 'unsafe-inline' is required by the existing inline Chart.js
        # scripts; external resources are restricted to self + jsDelivr.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data:; "
            "font-src 'self' https://cdn.jsdelivr.net; "
            "connect-src 'self'; "
            "frame-ancestors 'none'")
        return response

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(413)
    def too_large(e):
        return "Uploaded file is too large (maximum 16 MB).", 413

    @app.errorhandler(500)
    def server_error(e):
        return render_template("500.html"), 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1",
            host="127.0.0.1",
            port=int(os.environ.get("PORT", 5000)))
