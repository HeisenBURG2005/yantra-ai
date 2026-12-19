from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_security_headers_are_present():
    response = client.get("/")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["cache-control"] == "no-store"


def test_web_page_has_security_headers():
    response = client.get("/app")
    assert response.status_code == 200
    assert response.headers["x-frame-options"] == "DENY"


def test_hsts_is_not_sent_on_local_http():
    response = client.get("/")
    assert "strict-transport-security" not in response.headers
