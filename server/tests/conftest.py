import sys
from pathlib import Path

import pytest

# Let tests import app.py, models.py, etc. from the server folder
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app  # noqa: E402
from config import TestConfig  # noqa: E402
from extensions import db  # noqa: E402


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, username="bri", password="password123"):
    res = client.post("/api/signup", json={"username": username, "password": password})
    assert res.status_code == 201
    return res


@pytest.fixture()
def auth_client(client):
    """A test client that is already signed up and logged in as 'bri'."""
    register(client)
    return client


@pytest.fixture()
def other_client(app):
    """A second, separate browser: logged in as a different user 'sam'."""
    c = app.test_client()
    register(c, "sam")
    return c


TRIP = {
    "title": "Lisbon Getaway", "destination": "Lisbon, Portugal",
    "start_date": "2027-05-01", "end_date": "2027-05-07",
    "budget_cents": 200000, "currency": "USD", "notes": "Pastries!",
}


@pytest.fixture()
def trip(auth_client):
    res = auth_client.post("/api/trips", json=TRIP)
    assert res.status_code == 201
    return res.get_json()
