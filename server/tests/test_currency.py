from currency import SAMPLE_RATES_PER_USD, convert_cents, rate_between
from routes.trips import CURRENCIES


def test_every_currency_has_a_rate():
    assert set(CURRENCIES) == set(SAMPLE_RATES_PER_USD)


def test_convert_cents_math():
    assert convert_cents(100000, "USD", "EUR") == 92000      # $1,000.00 -> 920.00
    assert convert_cents(92000, "EUR", "USD") == 100000      # and back
    assert convert_cents(12345, "USD", "USD") == 12345       # same currency unchanged
    assert convert_cents(0, "USD", "JPY") == 0
    assert convert_cents(1, "USD", "EUR") == 1               # 0.92 cents rounds to 1
    assert rate_between("USD", "GBP") > 0


def test_summary_can_be_converted(auth_client, trip):
    base = f"/api/trips/{trip['id']}"
    auth_client.post(f"{base}/expenses", json={
        "description": "Hotel", "category": "lodging", "amount_cents": 50000, "spent_on": "2027-05-01"})
    plain = auth_client.get(f"{base}/summary").get_json()
    assert plain["converted"] is None

    res = auth_client.get(f"{base}/summary?convert_to=EUR")
    assert res.status_code == 200
    c = res.get_json()["converted"]
    assert c["currency"] == "EUR" and c["rate"] == 0.92
    assert c["budget_cents"] == 184000                       # $2,000.00 -> 1,840.00
    assert c["spent_cents"] == 46000
    assert c["remaining_cents"] == c["budget_cents"] - c["spent_cents"]
    assert c["by_category"]["lodging"] == 46000
    assert "not live" in c["note"]
    # the original numbers are untouched
    assert res.get_json()["spent_cents"] == 50000


def test_convert_to_same_currency_or_bad_currency(auth_client, trip):
    base = f"/api/trips/{trip['id']}/summary"
    assert auth_client.get(f"{base}?convert_to=USD").get_json()["converted"] is None
    assert auth_client.get(f"{base}?convert_to=XXX").status_code == 422


def test_conversion_does_not_bypass_ownership(auth_client, other_client, trip):
    assert other_client.get(f"/api/trips/{trip['id']}/summary?convert_to=EUR").status_code == 404
