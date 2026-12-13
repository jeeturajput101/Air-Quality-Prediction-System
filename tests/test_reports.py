import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app


def _client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_reports_page_and_generate():
    client = _client()
    client.post("/register", data={
        "username": "reportuser", "email": "rep@e.com",
        "password": "secret123", "confirm": "secret123"})
    client.post("/login", data={
        "identifier": "reportuser", "password": "secret123"})
    r = client.get("/reports/")
    assert r.status_code == 200
    r = client.post("/reports/generate", data={"kind": "pollution_csv"},
                    follow_redirects=True)
    assert r.status_code == 200
