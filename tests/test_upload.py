import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app


def _client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def _register(client):
    client.post("/register", data={
        "username": "uploader", "email": "up@e.com",
        "password": "secret123", "confirm": "secret123"})
    client.post("/login", data={
        "identifier": "uploader", "password": "secret123"})


def test_upload_valid_csv():
    client = _client()
    _register(client)
    csv_data = ("pm25,pm10,no2,so2,co,o3\n"
                "30,60,20,8,1.0,50\n40,80,25,9,1.2,45\n")
    r = client.post("/upload/", data={
        "dataset": (io.BytesIO(csv_data.encode()), "test.csv")},
        content_type="multipart/form-data", follow_redirects=True)
    assert r.status_code == 200
    assert b"uploaded successfully" in r.data or b"Preview" in r.data


def test_upload_missing_columns():
    client = _client()
    _register(client)
    csv_data = "a,b\n1,2\n"
    r = client.post("/upload/", data={
        "dataset": (io.BytesIO(csv_data.encode()), "bad.csv")},
        content_type="multipart/form-data", follow_redirects=True)
    assert r.status_code == 200
    assert b"Missing required" in r.data


def test_upload_rejects_non_csv():
    client = _client()
    _register(client)
    r = client.post("/upload/", data={
        "dataset": (io.BytesIO(b"x"), "file.txt")},
        content_type="multipart/form-data", follow_redirects=True)
    assert r.status_code == 200
    assert b"csv" in r.data.lower()
