import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from app import create_app
from database.db import init_db


@pytest.fixture()
def app():
    app = create_app()
    app.config["TESTING"] = True
    app.config["DATABASE_PATH"] = os.path.join(
        app.root_path, "instance", "test_air_quality.db")
    with app.app_context():
        init_db()
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def test_index(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"AirSense AI" in r.data


def test_auth_flow(client):
    r = client.post("/register", data={
        "username": "tester", "email": "t@example.com",
        "password": "secret123", "confirm": "secret123"},
        follow_redirects=True)
    assert r.status_code == 200
    r = client.post("/login", data={
        "identifier": "tester", "password": "secret123"},
        follow_redirects=True)
    assert r.status_code == 200
    assert b"Dashboard" in r.data or b"AQI" in r.data
    r = client.get("/logout", follow_redirects=True)
    assert r.status_code == 200


def test_login_required(client):
    r = client.get("/dashboard/")
    assert r.status_code == 302  # redirects to login
