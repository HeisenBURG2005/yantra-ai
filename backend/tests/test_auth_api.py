import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def signup(client, email="owner@shop.com", password="strong-pass-1"):
    return client.post("/signup", json={"email": email, "password": password})


def test_signup_logs_you_in(client):
    response = signup(client, email="Owner@Shop.com")
    assert response.status_code == 200
    assert response.json()["email"] == "owner@shop.com"
    assert client.get("/me").json()["email"] == "owner@shop.com"


def test_me_without_login_is_401(client):
    assert client.get("/me").status_code == 401


def test_login_works_from_another_browser(client):
    signup(client)
    other = TestClient(app)
    response = other.post(
        "/login", json={"email": "owner@shop.com", "password": "strong-pass-1"}
    )
    assert response.status_code == 200
    assert other.get("/me").json()["email"] == "owner@shop.com"


def test_wrong_password_and_unknown_email_look_the_same(client):
    signup(client)
    other = TestClient(app)
    wrong = other.post(
        "/login", json={"email": "owner@shop.com", "password": "wrong-pass-1"}
    )
    unknown = other.post(
        "/login", json={"email": "nobody@shop.com", "password": "strong-pass-1"}
    )
    assert wrong.status_code == 401
    assert unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_duplicate_signup_is_rejected(client):
    signup(client)
    response = signup(TestClient(app))
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_weak_password_is_rejected(client):
    response = signup(client, password="short")
    assert response.status_code == 400


def test_logout_ends_the_session(client):
    signup(client)
    assert client.post("/logout").status_code == 200
    assert client.get("/me").status_code == 401


def test_cookie_is_httponly(client):
    response = signup(client)
    assert "httponly" in response.headers["set-cookie"].lower()


def test_two_users_stay_separate(client):
    signup(client, email="a@shop.com")
    other = TestClient(app)
    signup(other, email="b@shop.com")
    assert client.get("/me").json()["email"] == "a@shop.com"
    assert other.get("/me").json()["email"] == "b@shop.com"


def test_fake_cookie_is_rejected(client):
    response = client.get("/me", headers={"Cookie": "yantra_session=fake-token"})
    assert response.status_code == 401


def wrong_login(client, email="owner@shop.com"):
    return client.post("/login", json={"email": email, "password": "wrong-pass-1"})


def right_login(client, email="owner@shop.com"):
    return client.post("/login", json={"email": email, "password": "strong-pass-1"})


def test_login_is_blocked_after_five_wrong_passwords(client):
    signup(client)
    other = TestClient(app)
    for _ in range(5):
        assert wrong_login(other).status_code == 401
    blocked = right_login(other)
    assert blocked.status_code == 429
    assert "Too many" in blocked.json()["detail"]


def test_good_login_resets_the_counter(client):
    signup(client)
    other = TestClient(app)
    for _ in range(4):
        assert wrong_login(other).status_code == 401
    assert right_login(other).status_code == 200
    for _ in range(4):
        assert wrong_login(other).status_code == 401


def test_one_blocked_email_does_not_block_another(client):
    signup(client, email="a@shop.com")
    signup(TestClient(app), email="b@shop.com")
    other = TestClient(app)
    for _ in range(5):
        wrong_login(other, "a@shop.com")
    assert wrong_login(other, "a@shop.com").status_code == 429
    assert right_login(other, "b@shop.com").status_code == 200


def test_many_failures_from_one_address_are_blocked(client):
    signup(client)
    other = TestClient(app)
    for number in range(20):
        assert wrong_login(other, f"nobody{number}@shop.com").status_code == 401
    assert right_login(other).status_code == 429


def test_too_many_signups_from_one_address_are_blocked():
    for number in range(10):
        response = signup(TestClient(app), email=f"user{number}@shop.com")
        assert response.status_code == 200
    blocked = signup(TestClient(app), email="user10@shop.com")
    assert blocked.status_code == 429
    assert "Too many" in blocked.json()["detail"]
