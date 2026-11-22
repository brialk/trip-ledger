from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Expense, ItineraryItem, Trip, User


def make_user(name="bri"):
    u = User(username=name)
    u.set_password("password123")
    db.session.add(u)
    db.session.commit()
    return u


def make_trip(user, **kw):
    t = Trip(
        user_id=user.id,
        title=kw.get("title", "Lisbon"),
        destination="Lisbon, Portugal",
        start_date=date(2027, 5, 1),
        end_date=kw.get("end_date", date(2027, 5, 7)),
        budget_cents=kw.get("budget_cents", 200000),
    )
    db.session.add(t)
    db.session.commit()
    return t


def test_password_is_hashed_and_checked(app):
    u = make_user()
    assert u.password_hash != "password123"
    assert u.check_password("password123")
    assert not u.check_password("wrong")
    assert "password_hash" not in u.to_dict()


def test_username_is_unique(app):
    make_user("bri")
    db.session.add(User(username="bri", password_hash="x"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_trip_end_before_start_is_rejected(app):
    u = make_user()
    db.session.add(
        Trip(user_id=u.id, title="x", destination="y",
             start_date=date(2027, 5, 9), end_date=date(2027, 5, 1))
    )
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_spent_cents_adds_up_and_deleting_trip_removes_children(app):
    u = make_user()
    t = make_trip(u)
    db.session.add_all([
        Expense(trip_id=t.id, description="Hotel", category="lodging",
                amount_cents=15000, spent_on=date(2027, 5, 1)),
        Expense(trip_id=t.id, description="Taxi", category="transport",
                amount_cents=2500, spent_on=date(2027, 5, 1)),
        ItineraryItem(trip_id=t.id, item_date=date(2027, 5, 2), title="Tram 28"),
    ])
    db.session.commit()
    assert t.spent_cents == 17500
    db.session.delete(t)
    db.session.commit()
    assert Expense.query.count() == 0
    assert ItineraryItem.query.count() == 0
