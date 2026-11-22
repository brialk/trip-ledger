def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok"}


def test_unknown_route_returns_json_404(client):
    res = client.get("/api/nope")
    assert res.status_code == 404
    assert res.get_json() == {"error": "Not found."}


def test_wrong_method_returns_json_405(client):
    res = client.post("/api/health")
    assert res.status_code == 405
    assert "error" in res.get_json()


def test_seed_runs_and_is_repeatable(app):
    from models import Trip, User
    from seed import seed

    seed()
    seed()  # second run must not duplicate
    assert User.query.count() == 1 and Trip.query.count() == 1
