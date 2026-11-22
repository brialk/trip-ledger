# TripLedger (Version 1 / MVP)

Plan a trip's itinerary **and** keep its spending on budget, in one place.

- **Backend:** Flask, SQLAlchemy, Flask-Migrate, Flask-Bcrypt (`server/`)
- **Frontend:** React 18, React Router, Vite (`client/`)
- **Auth:** session-based. A signed, HttpOnly cookie holds the user id; passwords are hashed with bcrypt.
- **Resources:** `trips` (belong to a user), `itinerary_items` and `expenses` (belong to a trip, so they are private too).

## Run it on your Mac (two Terminal tabs)

Project paths with spaces are fine, just keep the quotes.

### Tab 1: backend
```bash
cd "path/to/tripledger/server"

# 1. Make this project's OWN virtual environment (the fix for
#    "No such command 'db'" and "ModuleNotFoundError")
python3 -m venv .venv
source .venv/bin/activate
hash -r                      # forget any old cached python/flask
which python                 # must end in .../tripledger/server/.venv/bin/python

# 2. Install, set up the database, add demo data, run
pip install -r requirements.txt
cp ../.env.example .env      # then open .env and set SECRET_KEY to any long random text
flask db upgrade
flask seed                   # optional: demo user "demo" / password "demo-pass-123"
flask run                    # backend at http://127.0.0.1:5555
```
If you ever see `No such command 'db'` or `ModuleNotFoundError`, your terminal is using the wrong Python. Run `deactivate`, then repeat the `source .venv/bin/activate`, `hash -r`, `which python`, `pip install -r requirements.txt` lines above.

### Tab 2: frontend
```bash
cd "path/to/tripledger/client"
npm install
npm run dev                  # open http://localhost:5173
```
`ECONNREFUSED 127.0.0.1:5555` in this tab just means Tab 1 isn't running.

### Run the tests
```bash
cd server && source .venv/bin/activate && pytest
```

## User flows
1. **Sign up** (auto logged in) -> empty "My trips" page.
2. **Create a trip** (name, destination, dates, budget).
3. Open it -> **Itinerary** tab: add / edit / delete activities, tick "Booked".
4. **Budget** tab: add / edit / delete expenses; see budget, spent, left, per-category totals, and an over-budget warning.
5. **Edit or delete** the trip. **Log out / log in** any time.
6. Visiting a trip you don't own shows "Trip not found" (the server returns 404).

## API (all under `/api`, JSON)
| Method | Path | What | Login? |
|---|---|---|---|
| GET | `/health` | Is the backend up? | no |
| GET | `/options` | Categories and currency labels | no |
| POST | `/signup` | Create account and log in (201) | no |
| POST | `/login` | Log in (200) | no |
| DELETE | `/logout` | Log out (204) | no |
| GET | `/check_session` | Current user, or `{"user": null}` | no |
| GET / POST | `/trips` | List my trips / create one | yes |
| GET / PATCH / DELETE | `/trips/<id>` | One of my trips | yes |
| GET / POST | `/trips/<id>/items` | Itinerary items | yes |
| PATCH / DELETE | `/trips/<id>/items/<item_id>` | One item | yes |
| GET / POST | `/trips/<id>/expenses` | Expenses | yes |
| PATCH / DELETE | `/trips/<id>/expenses/<expense_id>` | One expense | yes |
| GET | `/trips/<id>/summary` | Budget, spent, left, per category | yes |

Errors always look like `{"error": "..."}` with 401 (not logged in), 404 (not found or not yours), 409 (taken username), 422 (bad input).

## Data model
`users(id, username, password_hash)` -> has many `trips(id, user_id, title, destination, start_date, end_date, budget_cents, currency, notes)` -> each has many `itinerary_items(item_date, start_time, title, category, location, booked, notes)` and `expenses(description, category, amount_cents, spent_on)`.
Money is stored as whole **cents** so there are no rounding bugs.

## Placeholders (visible in the UI, marked "v2", disabled)
- **Share trip** (read-only link for travel companions)
- **Drag to reorder** itinerary items
- **Convert currencies** (currency is only a label in v1)

## Known issues and limits (v1)
- No CSRF token; protection is the SameSite=Lax cookie only. `TODO(v2)` in `app.py`.
- No login rate limiting. `TODO(v2)` in `routes/auth.py`.
- Shrinking a trip's dates doesn't re-check existing itinerary items, so one can fall outside the new range. `TODO(v2)` in `routes/trips.py`.
- Expense dates are not limited to the trip dates on purpose (deposits are often paid before the trip).
- No password change, account deletion, or password reset.
- Lists are not paginated.
- Development setup only: Flask dev server, SQLite file, `SECRET_KEY` default is for development. Not deployed.
- The "Booked" checkbox updates after the server answers, so it can lag a moment on a slow connection.

## Git workflow
See `docs/GIT_GUIDE.md`.
