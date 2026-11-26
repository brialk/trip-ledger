from models import User


def signup(client, username="bri", password="password123"):
    return client.post("/api/signup", json={"username": username, "password": password})


def test_signup_creates_user_and_logs_in(client):
    res = signup(client)
    assert res.status_code == 201
    assert res.get_json()["user"]["username"] == "bri"
    assert "password" not in str(res.get_json())
    assert client.get("/api/check_session").get_json()["user"]["username"] == "bri"


def test_signup_stores_hash_not_password(client, app):
    signup(client)
    assert User.query.one().password_hash != "password123"


def test_signup_rejects_duplicates_case_insensitive(client):
    signup(client, "Bri")
    res = signup(client, "bri")
    assert res.status_code == 409
    assert "taken" in res.get_json()["error"]


def test_signup_validation(client):
    assert signup(client, "ab").status_code == 422             # too short
    assert signup(client, "has space").status_code == 422      # bad chars
    assert signup(client, "ok_name", "short").status_code == 422
    assert signup(client, "ok_name", "x" * 73).status_code == 422
    assert client.post("/api/signup", json={}).status_code == 422
    assert client.post("/api/signup", data="not json").status_code == 422
    assert client.post("/api/signup", json={"username": 5, "password": 5}).status_code == 422


def test_login_logout_flow(client):
    signup(client)
    assert client.delete("/api/logout").status_code == 204
    assert client.get("/api/check_session").get_json() == {"user": None}

    res = client.post("/api/login", json={"username": "BRI", "password": "password123"})
    assert res.status_code == 200
    assert client.get("/api/check_session").get_json()["user"]["username"] == "bri"


def test_login_wrong_password_and_unknown_user_look_identical(client):
    signup(client)
    client.delete("/api/logout")
    a = client.post("/api/login", json={"username": "bri", "password": "nope-nope"})
    b = client.post("/api/login", json={"username": "ghost", "password": "nope-nope"})
    assert a.status_code == b.status_code == 401
    assert a.get_json() == b.get_json()


def test_login_missing_fields(client):
    assert client.post("/api/login", json={}).status_code == 401


def test_check_session_when_logged_out_is_200_null(client):
    res = client.get("/api/check_session")
    assert res.status_code == 200
    assert res.get_json() == {"user": None}


def test_session_for_deleted_user_is_cleared(client, app):
    from extensions import db
    signup(client)
    db.session.delete(User.query.one())
    db.session.commit()
    assert client.get("/api/check_session").get_json() == {"user": None}


# ---------------------------------------------------------------- rate limiting (v2)
def wrong_login(client, username="bri"):
    return client.post("/api/login", json={"username": username, "password": "wrong-password"})


def test_too_many_wrong_passwords_locks_login_temporarily(client, app):
    signup(client)
    client.delete("/api/logout")
    limiter = app.extensions["login_limiter"]
    now = [1000.0]
    limiter.clock = lambda: now[0]

    for _ in range(5):
        assert wrong_login(client).status_code == 401
    res = wrong_login(client)
    assert res.status_code == 429
    assert "Too many" in res.get_json()["error"]
    assert int(res.headers["Retry-After"]) > 0

    # even the CORRECT password is refused during the lockout
    ok = client.post("/api/login", json={"username": "bri", "password": "password123"})
    assert ok.status_code == 429

    now[0] += 15 * 60 + 5          # wait out the window
    ok = client.post("/api/login", json={"username": "bri", "password": "password123"})
    assert ok.status_code == 200


def test_lockout_is_per_username_and_success_resets_count(client, app):
    signup(client, "bri")
    client.delete("/api/logout")
    signup(client, "sam")
    client.delete("/api/logout")
    for _ in range(5):
        wrong_login(client, "bri")
    assert wrong_login(client, "bri").status_code == 429
    # a different username from the same computer is not locked
    assert client.post("/api/login", json={"username": "sam", "password": "password123"}).status_code == 200
    client.delete("/api/logout")

    # 4 misses then a success clears the counter, so 4 more misses are still allowed
    for _ in range(4):
        wrong_login(client, "sam")
    assert client.post("/api/login", json={"username": "sam", "password": "password123"}).status_code == 200
    client.delete("/api/logout")
    for _ in range(4):
        assert wrong_login(client, "sam").status_code == 401
