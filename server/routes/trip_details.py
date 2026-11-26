"""Itinerary items and expenses. Both live inside a trip, so every route
first loads the trip through get_my_trip() (ownership check)."""
from flask import Blueprint, jsonify, request
from sqlalchemy import func

from currency import RATES_NOTE, convert_cents, rate_between
from extensions import db
from models import CATEGORIES, Expense, ItineraryItem
from routes.helpers import (
    ValidationError, error, json_body, login_required, one_of, opt_text,
    opt_time, req_cents, req_date, req_text,
)
from routes.trips import CURRENCIES, get_my_trip

details_bp = Blueprint("details", __name__)

NO_TRIP = "Trip not found."


def _in_trip_range(trip, day, label):
    if not (trip.start_date <= day <= trip.end_date):
        raise ValidationError(
            f"{label} must be between {trip.start_date} and {trip.end_date} (the trip dates)."
        )


# ------------------------------------------------------------ itinerary
def _clean_item(trip, data):
    day = req_date(data, "item_date", "Date")
    _in_trip_range(trip, day, "Date")
    booked = data.get("booked", False)
    if not isinstance(booked, bool):
        raise ValidationError("Booked must be true or false.")
    return {
        "item_date": day,
        "start_time": opt_time(data, "start_time", "Time"),
        "title": req_text(data, "title", "Title"),
        "category": one_of(data.get("category", "other"), CATEGORIES, "Category"),
        "location": opt_text(data, "location", "Location", 120),
        "booked": booked,
        "notes": opt_text(data, "notes", "Notes"),
    }


def _get_item(trip, item_id):
    return ItineraryItem.query.filter_by(id=item_id, trip_id=trip.id).first()


def _end_of_day_position(trip, day):
    """The position that puts a new item LAST on the given day."""
    highest = (
        db.session.query(func.max(ItineraryItem.position))
        .filter_by(trip_id=trip.id, item_date=day)
        .scalar()
    )
    return 0 if highest is None else highest + 1


@details_bp.get("/trips/<int:trip_id>/items")
@login_required
def list_items(user, trip_id):
    trip = get_my_trip(user, trip_id)
    if trip is None:
        return error(NO_TRIP, 404)
    return jsonify([i.to_dict() for i in trip.items]), 200


@details_bp.post("/trips/<int:trip_id>/items")
@login_required
def create_item(user, trip_id):
    trip = get_my_trip(user, trip_id)
    if trip is None:
        return error(NO_TRIP, 404)
    fields = _clean_item(trip, json_body())
    item = ItineraryItem(trip_id=trip.id, position=_end_of_day_position(trip, fields["item_date"]), **fields)
    db.session.add(item)
    db.session.commit()
    return jsonify(item.to_dict()), 201


@details_bp.put("/trips/<int:trip_id>/items/order")
@login_required
def reorder_items(user, trip_id):
    """Set the order of ONE day's items. Body: {"item_ids": [3, 1, 2]} (first = top)."""
    trip = get_my_trip(user, trip_id)
    if trip is None:
        return error(NO_TRIP, 404)
    ids = json_body().get("item_ids")
    if (
        not isinstance(ids, list)
        or not ids
        or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValidationError("item_ids must be a list of different item ids.")

    by_id = {i.id: i for i in trip.items}
    if any(i not in by_id for i in ids):
        return error("Itinerary item not found.", 404)   # also covers other trips' items
    days = {by_id[i].item_date for i in ids}
    if len(days) != 1:
        raise ValidationError("All items must be on the same day.")
    day = days.pop()
    if {i.id for i in trip.items if i.item_date == day} != set(ids):
        raise ValidationError("Include every item from that day, each one once.")

    for position, item_id in enumerate(ids):
        by_id[item_id].position = position
    db.session.commit()
    return jsonify([i.to_dict() for i in trip.items]), 200


@details_bp.patch("/trips/<int:trip_id>/items/<int:item_id>")
@login_required
def update_item(user, trip_id, item_id):
    trip = get_my_trip(user, trip_id)
    item = _get_item(trip, item_id) if trip else None
    if item is None:
        return error("Itinerary item not found.", 404)
    merged = item.to_dict()
    merged.update({k: v for k, v in json_body().items() if k in merged and k not in ("id", "trip_id")})
    fields = _clean_item(trip, merged)
    if fields["item_date"] != item.item_date:   # moved to another day: goes last there
        item.position = _end_of_day_position(trip, fields["item_date"])
    for key, value in fields.items():
        setattr(item, key, value)
    db.session.commit()
    return jsonify(item.to_dict()), 200


@details_bp.delete("/trips/<int:trip_id>/items/<int:item_id>")
@login_required
def delete_item(user, trip_id, item_id):
    trip = get_my_trip(user, trip_id)
    item = _get_item(trip, item_id) if trip else None
    if item is None:
        return error("Itinerary item not found.", 404)
    db.session.delete(item)
    db.session.commit()
    return "", 204


# ------------------------------------------------------------ expenses
def _clean_expense(trip, data):
    day = req_date(data, "spent_on", "Date")
    return {
        "description": req_text(data, "description", "Description"),
        "category": one_of(data.get("category", "other"), CATEGORIES, "Category"),
        "amount_cents": req_cents(data, "amount_cents", "Amount", minimum=1),
        "spent_on": day,
    }


def _get_expense(trip, expense_id):
    return Expense.query.filter_by(id=expense_id, trip_id=trip.id).first()


@details_bp.get("/trips/<int:trip_id>/expenses")
@login_required
def list_expenses(user, trip_id):
    trip = get_my_trip(user, trip_id)
    if trip is None:
        return error(NO_TRIP, 404)
    return jsonify([e.to_dict() for e in trip.expenses]), 200


@details_bp.post("/trips/<int:trip_id>/expenses")
@login_required
def create_expense(user, trip_id):
    trip = get_my_trip(user, trip_id)
    if trip is None:
        return error(NO_TRIP, 404)
    expense = Expense(trip_id=trip.id, **_clean_expense(trip, json_body()))
    db.session.add(expense)
    db.session.commit()
    return jsonify(expense.to_dict()), 201


@details_bp.patch("/trips/<int:trip_id>/expenses/<int:expense_id>")
@login_required
def update_expense(user, trip_id, expense_id):
    trip = get_my_trip(user, trip_id)
    expense = _get_expense(trip, expense_id) if trip else None
    if expense is None:
        return error("Expense not found.", 404)
    merged = expense.to_dict()
    merged.update({k: v for k, v in json_body().items() if k in merged and k not in ("id", "trip_id")})
    for key, value in _clean_expense(trip, merged).items():
        setattr(expense, key, value)
    db.session.commit()
    return jsonify(expense.to_dict()), 200


@details_bp.delete("/trips/<int:trip_id>/expenses/<int:expense_id>")
@login_required
def delete_expense(user, trip_id, expense_id):
    trip = get_my_trip(user, trip_id)
    expense = _get_expense(trip, expense_id) if trip else None
    if expense is None:
        return error("Expense not found.", 404)
    db.session.delete(expense)
    db.session.commit()
    return "", 204


# ------------------------------------------------------------ budget summary
@details_bp.get("/trips/<int:trip_id>/summary")
@login_required
def summary(user, trip_id):
    trip = get_my_trip(user, trip_id)
    if trip is None:
        return error(NO_TRIP, 404)
    by_category = {c: 0 for c in CATEGORIES}
    for e in trip.expenses:
        by_category[e.category] += e.amount_cents
    spent = trip.spent_cents
    budget = trip.budget_cents
    result = {
        "budget_cents": budget,
        "spent_cents": spent,
        "remaining_cents": budget - spent,   # negative means over budget
        "over_budget": spent > budget,
        "percent_used": round(spent / budget * 100) if budget else None,
        "by_category": by_category,
        "currency": trip.currency,
        "converted": None,
    }

    # Optional: ?convert_to=EUR also returns the same numbers in another currency
    target = request.args.get("convert_to")
    if target and target != trip.currency:
        if target not in CURRENCIES:
            raise ValidationError(f"convert_to must be one of: {', '.join(CURRENCIES)}.")
        c_budget = convert_cents(budget, trip.currency, target)
        c_spent = convert_cents(spent, trip.currency, target)
        result["converted"] = {
            "currency": target,
            "rate": float(round(rate_between(trip.currency, target), 6)),
            "budget_cents": c_budget,
            "spent_cents": c_spent,
            "remaining_cents": c_budget - c_spent,
            "by_category": {c: convert_cents(v, trip.currency, target) for c, v in by_category.items()},
            "note": RATES_NOTE,
        }
    return jsonify(result), 200
