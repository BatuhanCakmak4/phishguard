import pytest
from fastapi.testclient import TestClient

from phishguard.api.app import create_app

PHISH = {"subject": "Verify your account", "body": "Your account has been suspended, click here now"}

LOCAL = "http://127.0.0.1"  # TestClient's default host name is rejected


@pytest.fixture
def client(detector, tmp_path):
    with TestClient(create_app(detector, tmp_path / "db.sqlite", tmp_path), LOCAL) as client:
        yield client


def test_manual_analysis_is_stored(client):
    created = client.post("/api/analyze", json=PHISH)
    assert created.status_code == 200
    item = created.json()
    assert client.get(f"/api/history/{item['id']}").json() == item


def test_gmail_source_is_recorded(client):
    assert client.post("/api/analyze", json=PHISH).json()["source"] == "manual"
    assert client.post("/api/analyze", json=PHISH | {"source": "gmail"}).json()["source"] == "gmail"
    assert client.post("/api/analyze", json=PHISH | {"source": "other"}).status_code == 422


def test_foreign_host_name_is_rejected(client):
    assert client.get("/api/history", headers={"Host": "attacker.example"}).status_code == 400
    assert client.get("/api/history", headers={"Host": "localhost:8000"}).status_code == 200


def test_empty_input_is_rejected(client):
    assert client.post("/api/analyze", json={"subject": " ", "body": ""}).status_code == 422


def test_eml_upload(client):
    raw = b"From: a@example.com\nSubject: Verify your account\n\nclick here to confirm your identity"
    response = client.post("/api/analyze/eml", files={"file": ("a.eml", raw)})
    assert response.json()["source"] == "eml"
    assert client.post("/api/analyze/eml", files={"file": ("a.eml", b"\x89PNG....")}).status_code == 422


def test_large_upload_is_rejected(client):
    raw = b"Subject: x\n\n" + b"a" * (5 * 1024 * 1024)
    assert client.post("/api/analyze/eml", files={"file": ("a.eml", raw)}).status_code == 413


def test_history_filter_search_and_delete(client):
    first = client.post("/api/analyze", json=PHISH).json()
    client.post(
        "/api/analyze", json={"subject": "100% meeting notes", "body": "notes are attached for the team"}
    )
    assert client.get("/api/history", params={"q": "100%"}).json()["total"] == 1
    assert client.get("/api/history", params={"q": "%"}).json()["total"] == 1
    assert client.get("/api/history", params={"category": first["category"]}).json()["total"] >= 1
    assert client.delete(f"/api/history/{first['id']}").status_code == 204
    assert client.get(f"/api/history/{first['id']}").status_code == 404
    assert client.delete(f"/api/history/{first['id']}").status_code == 404


def test_dashboard_and_security_headers(client):
    page = client.get("/")
    assert page.status_code == 200 and "PhishGuard" in page.text
    assert "default-src 'self'" in page.headers["content-security-policy"]


def test_browsers_do_not_reuse_old_pages_or_store_mail(client):
    for path in ("/", "/static/app.js", "/static/report.js", "/static/style.css"):
        assert client.get(path).headers["cache-control"] == "no-cache"
    assert client.get("/api/history").headers["cache-control"] == "no-store"


def test_missing_model_is_reported(tmp_path):
    with TestClient(create_app(None, tmp_path / "db.sqlite", tmp_path), LOCAL) as client:
        assert client.get("/api/health").json()["model_loaded"] is False
        assert client.post("/api/analyze", json=PHISH).status_code == 503
        assert client.get("/api/model").status_code == 404
