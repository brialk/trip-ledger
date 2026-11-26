ITEM = {"item_date": "2027-05-02", "start_time": "09:30", "title": "Tram 28",
        "category": "transport", "location": "Alfama", "booked": True, "notes": "bring coins"}


def make_shared_trip(auth_client, trip):
    auth_client.post(f"/api/trips/{trip['id']}/items", json=ITEM)
    auth_client.post(f"/api/trips/{trip['id']}/expenses", json={
        "description": "Secret hotel", "category": "lodging", "amount_cents": 77777, "spent_on": "2027-05-01"})
    return auth_client.post(f"/api/trips/{trip['id']}/share").get_json()["share_token"]


def test_create_share_link_is_idempotent_and_hard_to_guess(auth_client, trip):
    a = auth_client.post(f"/api/trips/{trip['id']}/share")
    assert a.status_code == 200
    token = a.get_json()["share_token"]
    assert len(token) >= 20
    assert auth_client.post(f"/api/trips/{trip['id']}/share").get_json()["share_token"] == token
    # the owner sees the token on their own trip
    assert auth_client.get(f"/api/trips/{trip['id']}").get_json()["share_token"] == token


def test_anyone_with_the_link_sees_only_the_itinerary(auth_client, trip, app):
    token = make_shared_trip(auth_client, trip)
    stranger = app.test_client()                      # not logged in at all
    res = stranger.get(f"/api/shared/{token}")
    assert res.status_code == 200
    data = res.get_json()
    assert data["trip"]["title"] == "Lisbon Getaway"
    assert [i["title"] for i in data["items"]] == ["Tram 28"]
    assert res.headers["Cache-Control"] == "no-store"
    assert res.headers["X-Robots-Tag"] == "noindex"

    text = res.get_data(as_text=True).lower()
    for secret in ["budget", "77777", "secret hotel", "expense", "user", "\"bri\"", "spent", "share_token"]:
        assert secret not in text, secret


def test_shared_link_is_read_only(auth_client, trip, app):
    token = make_shared_trip(auth_client, trip)
    stranger = app.test_client()
    assert stranger.post(f"/api/shared/{token}", json={}).status_code == 405
    assert stranger.delete(f"/api/shared/{token}").status_code == 405
    assert stranger.patch(f"/api/trips/{trip['id']}", json={"title": "x"}).status_code == 401
    assert stranger.get(f"/api/trips/{trip['id']}/expenses").status_code == 401


def test_stop_sharing_kills_the_link_and_a_new_link_is_different(auth_client, trip, app):
    token = make_shared_trip(auth_client, trip)
    assert auth_client.delete(f"/api/trips/{trip['id']}/share").status_code == 204
    assert app.test_client().get(f"/api/shared/{token}").status_code == 404
    assert auth_client.get(f"/api/trips/{trip['id']}").get_json()["share_token"] is None
    new = auth_client.post(f"/api/trips/{trip['id']}/share").get_json()["share_token"]
    assert new != token
    assert app.test_client().get(f"/api/shared/{token}").status_code == 404   # old stays dead


def test_bad_tokens_are_404(client):
    assert client.get("/api/shared/not-a-real-token").status_code == 404
    assert client.get("/api/shared/" + "x" * 200).status_code == 404


def test_deleting_the_trip_kills_the_link(auth_client, trip, app):
    token = make_shared_trip(auth_client, trip)
    auth_client.delete(f"/api/trips/{trip['id']}")
    assert app.test_client().get(f"/api/shared/{token}").status_code == 404


def test_only_the_owner_can_manage_sharing(auth_client, other_client, trip, client):
    assert other_client.post(f"/api/trips/{trip['id']}/share").status_code == 404
    assert other_client.delete(f"/api/trips/{trip['id']}/share").status_code == 404
    token = auth_client.post(f"/api/trips/{trip['id']}/share").get_json()["share_token"]
    assert other_client.delete(f"/api/trips/{trip['id']}/share").status_code == 404
    assert client.get(f"/api/shared/{token}").status_code == 200   # still shared
    from conftest import register
    anon = client.application.test_client()
    assert anon.post(f"/api/trips/{trip['id']}/share").status_code == 401
