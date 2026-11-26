"""CSRF protection (v2).

The problem: browsers attach your login cookie to EVERY request to our site, even one
triggered by a different, evil website. So a bad site could secretly make your browser
send "delete this trip".

The fix: when you log in, the server makes a random secret token and also hands it to our
React app. For every request that CHANGES data (POST, PATCH, DELETE...) React must send
the token in the X-CSRF-Token header. An evil site can make your browser send the cookie,
but it cannot read our token, so its requests are refused with 403.
"""
import hmac
import secrets

from flask import current_app, request, session

from routes.helpers import error

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
# There is no session yet when these run, so there is no token to check.
EXEMPT_PATHS = {"/api/login", "/api/signup"}


def start_csrf_token():
    """Make a fresh token for this session (called at login and signup)."""
    session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def current_csrf_token():
    """The session's token, creating one if an older session doesn't have it yet."""
    return session.get("csrf_token") or start_csrf_token()


def check_csrf():
    """Runs before every request (see app.py)."""
    if not current_app.config.get("CSRF_ENABLED", True):
        return None
    if request.method in SAFE_METHODS or request.path in EXEMPT_PATHS:
        return None
    expected = session.get("csrf_token", "")
    sent = request.headers.get("X-CSRF-Token", "")
    # compare_digest takes the same time however many characters match
    if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
        return error("Missing or invalid security token. Refresh the page and try again.", 403)
    return None
