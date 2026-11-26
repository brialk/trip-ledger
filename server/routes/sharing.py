"""Share a trip with a read-only link (v2).

The owner can create a link like  /shared/<random token>.  Anyone who has the link can see
the trip's title, dates, notes and itinerary. They can NOT see the budget, the expenses,
the owner's username, or change anything. The owner can turn the link off at any time.
"""
import secrets

from flask import Blueprint, jsonify

from extensions import db
from models import Trip
from routes.helpers import error, login_required
from routes.trips import get_my_trip

sharing_bp = Blueprint("sharing", __name__)


@sharing_bp.post("/trips/<int:trip_id>/share")
@login_required
def create_share_link(user, trip_id):
    trip = get_my_trip(user, trip_id)
    if trip is None:
        return error("Trip not found.", 404)
    if trip.share_token is None:   # asking twice just returns the same link
        trip.share_token = secrets.token_urlsafe(16)  # 128 bits of randomness, impossible to guess
        db.session.commit()
    return jsonify({"share_token": trip.share_token}), 200


@sharing_bp.delete("/trips/<int:trip_id>/share")
@login_required
def stop_sharing(user, trip_id):
    trip = get_my_trip(user, trip_id)
    if trip is None:
        return error("Trip not found.", 404)
    trip.share_token = None        # the old link stops working immediately
    db.session.commit()
    return "", 204


@sharing_bp.get("/shared/<token>")
def view_shared_trip(token):
    """PUBLIC: no login needed, the secret token is the key."""
    trip = Trip.query.filter_by(share_token=token).first() if len(token) <= 64 else None
    if trip is None:
        return error("This share link isn't valid (it may have been turned off).", 404)
    # Hand-pick the safe fields. Never send budget, expenses, ids or the owner.
    body = {
        "trip": {
            "title": trip.title,
            "destination": trip.destination,
            "start_date": trip.start_date.isoformat(),
            "end_date": trip.end_date.isoformat(),
            "notes": trip.notes,
        },
        "items": [
            {
                "item_date": i.item_date.isoformat(),
                "start_time": i.start_time,
                "title": i.title,
                "category": i.category,
                "location": i.location,
                "booked": i.booked,
                "notes": i.notes,
            }
            for i in trip.items
        ],
    }
    res = jsonify(body)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Robots-Tag"] = "noindex"   # ask search engines not to list it
    return res, 200
