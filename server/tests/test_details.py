import pytest

ITEM = {"item_date": "2027-05-02", "start_time": "09:30", "title": "Tram 28",
        "category": "transport", "location": "Alfama", "booked": False, "notes": ""}
EXP = {"description": "Hotel", "category": "lodging", "amount_cents": 15000, "spent_on": "2027-05-01"}


# ------------------------------------------------------------ items
def test_item_crud(auth_client, trip):
    base = f"/api/trips/{trip['id']}/items"
    res = auth_client.post(base, json=ITEM)
    assert res.status_code == 201
    iid = res.get_json()["id"]

    assert len(auth_client.get(base).get_json()) == 1
    res = auth_client.patch(f"{base}/{iid}", json={"booked": True, "title": "Tram 28 tickets"})
    assert res.status_code == 200
    assert res.get_json()["booked"] is True and res.get_json()["location"] == "Alfama"
    assert auth_client.delete(f"{base}/{iid}").status_code == 204
    assert auth_client.get(base).get_json() == []


def test_items_sorted_by_date_then_time(auth_client, trip):
    base = f"/api/trips/{trip['id']}/items"
    for d, t, name in [("2027-05-03", "08:00", "c"), ("2027-05-02", "15:00", "b"), ("2027-05-02", "09:00", "a")]:
        auth_client.post(base, json={**ITEM, "item_date": d, "start_time": t, "title": name})
    assert [i["title"] for i in auth_client.get(base).get_json()] == ["a", "b", "c"]


@pytest.mark.parametrize("change", [
    {"title": ""}, {"item_date": "2030-01-01"}, {"item_date": "2027-04-30"},
    {"start_time": "25:99"}, {"start_time": "9am"}, {"category": "spaceship"},
    {"booked": "yes"}, {"item_date": None},
])
def test_item_validation(auth_client, trip, change):
    res = auth_client.post(f"/api/trips/{trip['id']}/items", json={**ITEM, **change})
    assert res.status_code == 422, change


def test_item_time_is_optional(auth_client, trip):
    res = auth_client.post(f"/api/trips/{trip['id']}/items", json={**ITEM, "start_time": ""})
    assert res.status_code == 201 and res.get_json()["start_time"] is None


# ------------------------------------------------------------ expenses
def test_expense_crud(auth_client, trip):
    base = f"/api/trips/{trip['id']}/expenses"
    res = auth_client.post(base, json=EXP)
    assert res.status_code == 201
    eid = res.get_json()["id"]
    assert auth_client.patch(f"{base}/{eid}", json={"amount_cents": 20000}).get_json()["amount_cents"] == 20000
    assert auth_client.get(f"/api/trips/{trip['id']}").get_json()["spent_cents"] == 20000
    assert auth_client.delete(f"{base}/{eid}").status_code == 204
    assert auth_client.get(base).get_json() == []


@pytest.mark.parametrize("change", [
    {"amount_cents": 0}, {"amount_cents": -100}, {"amount_cents": 9.99},
    {"amount_cents": "100"}, {"description": " "}, {"category": "yacht"},
    {"spent_on": "yesterday"},
])
def test_expense_validation(auth_client, trip, change):
    res = auth_client.post(f"/api/trips/{trip['id']}/expenses", json={**EXP, **change})
    assert res.status_code == 422, change


# ------------------------------------------------------------ summary
def test_summary_math_and_over_budget(auth_client, trip):
    base = f"/api/trips/{trip['id']}"
    auth_client.post(f"{base}/expenses", json=EXP)  # 150.00 lodging
    auth_client.post(f"{base}/expenses", json={**EXP, "description": "Dinner", "category": "food", "amount_cents": 4550})
    s = auth_client.get(f"{base}/summary").get_json()
    assert s["budget_cents"] == 200000 and s["spent_cents"] == 19550
    assert s["remaining_cents"] == 180450 and s["over_budget"] is False
    assert s["by_category"]["lodging"] == 15000 and s["by_category"]["food"] == 4550
    assert s["percent_used"] == 10

    auth_client.post(f"{base}/expenses", json={**EXP, "amount_cents": 200000})
    s = auth_client.get(f"{base}/summary").get_json()
    assert s["over_budget"] is True and s["remaining_cents"] < 0


def test_summary_zero_budget_has_no_percent(auth_client):
    from conftest import TRIP
    t = auth_client.post("/api/trips", json={**TRIP, "budget_cents": 0}).get_json()
    assert auth_client.get(f"/api/trips/{t['id']}/summary").get_json()["percent_used"] is None


# ------------------------------------------------------------ security
def test_everything_requires_login(client):
    for path in ["items", "expenses", "summary"]:
        assert client.get(f"/api/trips/1/{path}").status_code == 401
    assert client.post("/api/trips/1/items", json=ITEM).status_code == 401
    assert client.post("/api/trips/1/expenses", json=EXP).status_code == 401


def test_other_user_cannot_touch_my_trip_children(auth_client, other_client, trip):
    tid = trip["id"]
    item = auth_client.post(f"/api/trips/{tid}/items", json=ITEM).get_json()
    exp = auth_client.post(f"/api/trips/{tid}/expenses", json=EXP).get_json()

    for method, path, body in [
        ("get", f"/api/trips/{tid}/items", None),
        ("post", f"/api/trips/{tid}/items", ITEM),
        ("patch", f"/api/trips/{tid}/items/{item['id']}", {"title": "x"}),
        ("delete", f"/api/trips/{tid}/items/{item['id']}", None),
        ("get", f"/api/trips/{tid}/expenses", None),
        ("post", f"/api/trips/{tid}/expenses", EXP),
        ("patch", f"/api/trips/{tid}/expenses/{exp['id']}", {"amount_cents": 1}),
        ("delete", f"/api/trips/{tid}/expenses/{exp['id']}", None),
        ("get", f"/api/trips/{tid}/summary", None),
    ]:
        res = getattr(other_client, method)(path, **({"json": body} if body else {}))
        assert res.status_code == 404, (method, path)

    assert len(auth_client.get(f"/api/trips/{tid}/items").get_json()) == 1
    assert len(auth_client.get(f"/api/trips/{tid}/expenses").get_json()) == 1


def test_item_id_from_another_trip_is_404(auth_client, trip):
    from conftest import TRIP
    t2 = auth_client.post("/api/trips", json=TRIP).get_json()
    item = auth_client.post(f"/api/trips/{trip['id']}/items", json=ITEM).get_json()
    # right user, but the item belongs to a different trip
    assert auth_client.patch(f"/api/trips/{t2['id']}/items/{item['id']}", json={"title": "x"}).status_code == 404
    assert auth_client.delete(f"/api/trips/{t2['id']}/items/{item['id']}").status_code == 404
