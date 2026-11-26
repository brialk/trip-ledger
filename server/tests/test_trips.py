from conftest import TRIP


def test_trips_require_login(client):
    assert client.get("/api/trips").status_code == 401
    assert client.post("/api/trips", json=TRIP).status_code == 401
    assert client.get("/api/trips/1").status_code == 401
    assert client.patch("/api/trips/1", json={}).status_code == 401
    assert client.delete("/api/trips/1").status_code == 401


def test_options_is_public(client):
    data = client.get("/api/options").get_json()
    assert "food" in data["categories"] and "USD" in data["currencies"]


def test_create_and_list(auth_client):
    res = auth_client.post("/api/trips", json=TRIP)
    assert res.status_code == 201
    body = res.get_json()
    assert body["title"] == "Lisbon Getaway" and body["spent_cents"] == 0
    assert len(auth_client.get("/api/trips").get_json()) == 1


def test_get_update_delete(auth_client, trip):
    tid = trip["id"]
    assert auth_client.get(f"/api/trips/{tid}").get_json()["destination"] == "Lisbon, Portugal"

    res = auth_client.patch(f"/api/trips/{tid}", json={"title": "Lisbon Long Weekend", "budget_cents": 150000})
    assert res.status_code == 200
    assert res.get_json()["title"] == "Lisbon Long Weekend"
    assert res.get_json()["destination"] == "Lisbon, Portugal"  # untouched field kept

    assert auth_client.delete(f"/api/trips/{tid}").status_code == 204
    assert auth_client.get(f"/api/trips/{tid}").status_code == 404
    assert auth_client.get("/api/trips").get_json() == []


def test_validation(auth_client, trip):
    bad = [
        {**TRIP, "title": "  "},
        {**TRIP, "destination": None},
        {**TRIP, "start_date": "05/01/2027"},
        {**TRIP, "start_date": "2027-02-30"},
        {**TRIP, "end_date": "2027-04-01"},          # before start
        {**TRIP, "budget_cents": -5},
        {**TRIP, "budget_cents": 12.5},
        {**TRIP, "budget_cents": True},
        {**TRIP, "budget_cents": "500"},
        {**TRIP, "currency": "XXX"},
        {**TRIP, "title": "x" * 121},
    ]
    for payload in bad:
        res = auth_client.post("/api/trips", json=payload)
        assert res.status_code == 422, payload
        assert "error" in res.get_json()
    # PATCH that breaks the date rule is rejected too
    res = auth_client.patch(f"/api/trips/{trip['id']}", json={"end_date": "2027-01-01"})
    assert res.status_code == 422
    assert auth_client.post("/api/trips", data="nope").status_code == 422


def test_cannot_set_user_id_or_id(auth_client, other_client):
    res = auth_client.post("/api/trips", json={**TRIP, "user_id": 999, "id": 999})
    assert res.status_code == 201
    assert res.get_json()["id"] != 999
    # and it belongs to the logged-in user, so sam cannot see it
    assert other_client.get("/api/trips").get_json() == []


def test_other_users_trip_is_404_everywhere(auth_client, other_client, trip):
    tid = trip["id"]
    assert other_client.get(f"/api/trips/{tid}").status_code == 404
    assert other_client.patch(f"/api/trips/{tid}", json={"title": "hacked"}).status_code == 404
    assert other_client.delete(f"/api/trips/{tid}").status_code == 404
    # still intact for the owner
    assert auth_client.get(f"/api/trips/{tid}").get_json()["title"] == "Lisbon Getaway"


def test_lists_are_separate_per_user(auth_client, other_client, trip):
    assert len(auth_client.get("/api/trips").get_json()) == 1
    assert other_client.get("/api/trips").get_json() == []


def test_shrinking_dates_is_blocked_when_items_would_fall_outside(auth_client, trip):
    tid = trip["id"]
    auth_client.post(f"/api/trips/{tid}/items", json={
        "item_date": "2027-05-06", "title": "Sintra", "category": "activities"})
    # trip is May 1-7; ending on May 4 would strand the May 6 item
    res = auth_client.patch(f"/api/trips/{tid}", json={"end_date": "2027-05-04"})
    assert res.status_code == 422
    assert "Sintra" in res.get_json()["error"]
    assert auth_client.get(f"/api/trips/{tid}").get_json()["end_date"] == "2027-05-07"  # unchanged
    # extending, or shrinking without stranding anything, still works
    assert auth_client.patch(f"/api/trips/{tid}", json={"end_date": "2027-05-10"}).status_code == 200
    assert auth_client.patch(f"/api/trips/{tid}", json={"end_date": "2027-05-06"}).status_code == 200
