import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app


def _client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_prediction_pages_load():
    client = _client()
    client.post("/register", data={
        "username": "preduser", "email": "pred@e.com",
        "password": "secret123", "confirm": "secret123"})
    client.post("/login", data={
        "identifier": "preduser", "password": "secret123"})
    r = client.get("/prediction/")
    assert r.status_code == 200


def test_api_predict_validates_input():
    client = _client()
    client.post("/register", data={
        "username": "preduser2", "email": "pred2@e.com",
        "password": "secret123", "confirm": "secret123"})
    client.post("/login", data={
        "identifier": "preduser2", "password": "secret123"})
    r = client.post("/prediction/api/predict",
                    json={"pm25": 30, "pm10": 60})
    # Either 200 (model trained) or 503 (model missing) — never 500.
    assert r.status_code in (200, 503)
    r = client.post("/prediction/api/predict", json={"bad": 1})
    assert r.status_code == 400
