import pytest

from conftest import TRIP


@pytest.fixture()
def csrf_client(app):
    app.config["CSRF_ENABLED"] = True   # turn the protection on for these tests
    return app.test_client()


def login_token(client, username="bri"):
    res = client.post("/api/signup", json={"username": username, "password": "password123"})
    assert res.status_code == 201          # signup itself needs no token
    return res.get_json()["csrf_token"]


def test_signup_and_login_return_a_token(csrf_client):
    token = login_token(csrf_client)
    assert isinstance(token, str) and len(token) >= 20
    csrf_client.delete("/api/logout", headers={"X-CSRF-Token": token})
    res = csrf_client.post("/api/login", json={"username": "bri", "password": "password123"})
    assert res.status_code == 200 and res.get_json()["csrf_token"] != token


def test_changes_without_the_token_are_refused(csrf_client):
    token = login_token(csrf_client)
    assert csrf_client.post("/api/trips", json=TRIP).status_code == 403
    assert csrf_client.post("/api/trips", json=TRIP, headers={"X-CSRF-Token": "wrong"}).status_code == 403
    assert csrf_client.post("/api/trips", json=TRIP, headers={"X-CSRF-Token": "naïve-ünicode"}).status_code == 403
    ok = csrf_client.post("/api/trips", json=TRIP, headers={"X-CSRF-Token": token})
    assert ok.status_code == 201


def test_patch_and_delete_need_the_token_too(csrf_client):
    token = login_token(csrf_client)
    h = {"X-CSRF-Token": token}
    tid = csrf_client.post("/api/trips", json=TRIP, headers=h).get_json()["id"]
    assert csrf_client.patch(f"/api/trips/{tid}", json={"title": "x"}).status_code == 403
    assert csrf_client.delete(f"/api/trips/{tid}").status_code == 403
    assert csrf_client.patch(f"/api/trips/{tid}", json={"title": "x"}, headers=h).status_code == 200
    assert csrf_client.delete(f"/api/trips/{tid}", headers=h).status_code == 204


def test_reading_data_needs_no_token(csrf_client):
    login_token(csrf_client)
    assert csrf_client.get("/api/trips").status_code == 200
    assert csrf_client.get("/api/health").status_code == 200


def test_check_session_returns_the_same_token(csrf_client):
    token = login_token(csrf_client)
    data = csrf_client.get("/api/check_session").get_json()
    assert data["csrf_token"] == token


def test_logged_out_check_session_has_no_token(csrf_client):
    assert csrf_client.get("/api/check_session").get_json() == {"user": None}


def test_old_token_stops_working_after_logout_and_new_login(csrf_client):
    old = login_token(csrf_client)
    csrf_client.delete("/api/logout", headers={"X-CSRF-Token": old})
    new = csrf_client.post("/api/login", json={"username": "bri", "password": "password123"}).get_json()["csrf_token"]
    assert csrf_client.post("/api/trips", json=TRIP, headers={"X-CSRF-Token": old}).status_code == 403
    assert csrf_client.post("/api/trips", json=TRIP, headers={"X-CSRF-Token": new}).status_code == 201
