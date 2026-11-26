# TripLedger

## Project description

TripLedger is a full-stack vacation planner. Most people plan a trip's days in a notes app and track
spending in a spreadsheet, so the plan and the money drift apart. TripLedger keeps both in one
place: a day-by-day **itinerary** and a **budget** that updates as you log expenses, so you can see
whether you are on budget *during* the trip, not after it.

Each traveler has a private account. Trips belong to the logged-in user, and each trip owns its
itinerary items and expenses. Nobody else can read or change them, unless the owner chooses to
share a read-only itinerary link.

**Version 2** adds trip sharing, currency conversion, drag-and-drop reordering, and security
hardening (CSRF protection and login rate limiting).

## Tech stack

| Layer | Tools |
| --- | --- |
| Frontend | React 18, React Router 6, Vite 5, plain CSS, `fetch` (no UI library) |
| Backend | Python 3, Flask 3, Flask-SQLAlchemy (SQLAlchemy 2), Flask-Migrate (Alembic), Flask-Bcrypt |
| Database | SQLite (a file, no install needed). Switch with the `DATABASE_URL` setting |
| Authentication | Server-side sessions: a signed, HttpOnly cookie. Passwords hashed with bcrypt |
| Security | CSRF token on every change, login rate limiting, ownership checks on every route |
| Testing | pytest (75 backend tests) |
| Tooling | Git and GitHub, VS Code, npm, pip with a virtual environment |

## Overview of features

**Accounts**
- Sign up, log in, log out. You stay logged in for 7 days.
- Passwords are hashed. Wrong-username and wrong-password messages are identical.
- After 5 wrong passwords in 15 minutes, that username from that computer is locked out for a while.

**Trips** (belong to the logged-in user)
- Create, view, edit and delete trips: name, destination, dates, budget, currency label, notes.
- Changing a trip's dates is blocked if it would leave itinerary items outside the new dates.

**Itinerary** (belongs to a trip)
- Add, edit and delete activities with a date, optional time, category, place, notes and a Booked checkbox.
- Activities are grouped by day. **Reorder** a day by dragging, with the arrow buttons, or with **Sort by time**.

**Budget** (belongs to a trip)
- Add, edit and delete expenses. See budget, spent, left, a progress bar, totals per category, and an over-budget warning.
- **Currency conversion:** show the budget figures in another currency. v2 uses sample rates, clearly labelled as not live.

**Sharing**
- Create a private **read-only link** to the itinerary. Anyone with the link sees the plan, but never the budget, expenses or your username.
- Turn the link off at any time. The old link stops working immediately.

**Safety and polish**
- Another user's trip looks like it doesn't exist (404). Ids can't be guessed.
- Loading, error and empty states on every screen. Delete buttons ask for confirmation. Works on a phone-width screen.

## Set up and run

You need **Python 3.10+**, **Node.js 18+** and **Git**. These steps are for a Mac. Windows is the
same idea with different activate commands.

### 1. Get the code
```bash
git clone https://github.com/YOUR-USERNAME/tripledger.git
cd tripledger
```
Or open your existing `tripledger` folder in VS Code (File > Open Folder).

### 2. Backend (Terminal tab 1)
In VS Code, open the terminal with Ctrl+` and run:
```bash
cd server

# Make this project's OWN virtual environment. This is also the fix for
# "No such command 'db'" and "ModuleNotFoundError".
python3 -m venv .venv
source .venv/bin/activate
hash -r                      # forget any old cached python/flask
which python                 # must end in .../tripledger/server/.venv/bin/python

pip install -r requirements.txt

# Create your secret settings file (it is never committed to Git)
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))" > .env

flask db upgrade             # creates or updates the database tables
flask seed                   # optional: demo user "demo" / password "demo-pass-123"
flask run                    # backend at http://127.0.0.1:5555
```
Leave this tab running. If `flask run` shows port 5000, your hidden `.flaskenv` file is missing.
Run `flask run --port 5555` instead.

### 3. Frontend (Terminal tab 2)
Click the `+` in the terminal panel to open a second tab:
```bash
cd client
npm install
npm run dev
```
Open **http://localhost:5173**.

### 4. Run the tests
```bash
cd server
source .venv/bin/activate
pytest                       # expect: 75 passed
```

### Upgrading an existing Version 1 database
After copying the v2 files, run `flask db upgrade` once from the `server` folder. It adds the
share-link column and the itinerary order column, and keeps your existing data. Existing itinerary
items are put in time order within each day.

### Troubleshooting
- `ECONNREFUSED 127.0.0.1:5555` in the frontend tab means the backend isn't running (step 2).
- `No such command 'db'` or `ModuleNotFoundError` means the wrong Python is active. Run `deactivate`,
  then repeat `source .venv/bin/activate`, `hash -r`, `which python`, `pip install -r requirements.txt`.
- A new terminal doesn't remember the virtual environment. Run `source .venv/bin/activate` inside `server` again.
- "Missing or invalid security token": refresh the page. The token is created at login.

## How it is organized

```
tripledger/
├── README.md
├── .gitignore, .env.example
├── docs/GIT_GUIDE.md          how to push to GitHub in small commits
├── server/                    Flask backend
│   ├── app.py                 builds the app, registers routes, JSON error handlers
│   ├── config.py              settings (cookies, database, limits)
│   ├── extensions.py          database, migration and bcrypt objects
│   ├── models.py              User, Trip, ItineraryItem, Expense
│   ├── csrf.py                CSRF token creation and checking         (v2)
│   ├── rate_limit.py          login attempt limiter                    (v2)
│   ├── currency.py            sample exchange rates and conversion     (v2)
│   ├── seed.py                demo data
│   ├── routes/                auth, trips, trip_details, sharing (v2), helpers, health
│   ├── migrations/            database version history
│   └── tests/                 75 automated tests
└── client/                    React frontend
    └── src/
        ├── api.js             every request goes through here (adds the CSRF header)
        ├── context/AuthContext.jsx
        ├── pages/             AuthForm, TripsPage, TripDetail, SharedTrip (v2), NotFound
        └── components/        forms, tabs, BudgetBar, ShareTrip (v2), ConfirmButton, ...
```

## API reference

All paths start with `/api` and use JSON. Errors look like `{"error": "..."}`.

| Method | Path | What it does | Login needed |
| --- | --- | --- | --- |
| GET | `/health` | Is the backend up? | no |
| GET | `/options` | Categories and currencies | no |
| POST | `/signup` | Create an account and log in (201) | no |
| POST | `/login` | Log in (200). 429 after too many failures | no |
| DELETE | `/logout` | Log out (204) | no |
| GET | `/check_session` | Current user and CSRF token, or `{"user": null}` | no |
| GET, POST | `/trips` | List my trips, create one | yes |
| GET, PATCH, DELETE | `/trips/<id>` | One of my trips | yes |
| GET, POST | `/trips/<id>/items` | Itinerary items | yes |
| PUT | `/trips/<id>/items/order` | Set one day's order: `{"item_ids": [3, 1, 2]}` | yes |
| PATCH, DELETE | `/trips/<id>/items/<item_id>` | One item | yes |
| GET, POST | `/trips/<id>/expenses` | Expenses | yes |
| PATCH, DELETE | `/trips/<id>/expenses/<expense_id>` | One expense | yes |
| GET | `/trips/<id>/summary` | Budget, spent, left, per category. Add `?convert_to=EUR` for converted numbers | yes |
| POST, DELETE | `/trips/<id>/share` | Create or turn off the read-only link | yes |
| GET | `/shared/<token>` | Public read-only itinerary | no (the token is the key) |

Status codes: 200 OK, 201 created, 204 done with nothing to return, 401 not logged in, 403 bad
security token, 404 not found or not yours, 409 already exists, 422 invalid data, 429 too many login attempts.

## Data model

`users(id, username, password_hash)` has many `trips(id, user_id, title, destination, start_date,
end_date, budget_cents, currency, notes, share_token)`. Each trip has many
`itinerary_items(item_date, start_time, position, title, category, location, booked, notes)` and
`expenses(description, category, amount_cents, spent_on)`. Money is stored as whole **cents**, so
there are no rounding bugs.

## Known issues and limits

- **Currency rates are samples, not live.** They live in `server/currency.py` and are labelled as estimates in the app. Replace them with an exchange-rate service for real use.
- **The login limiter is in memory.** Its counts reset when the server restarts, and each server process has its own counts. Use Redis or Flask-Limiter in production.
- **Login and signup are exempt from the CSRF check**, because there is no session yet. Everything that changes data after login is protected.
- Anyone who has a share link can see that itinerary until the owner turns the link off.
- Drag and drop uses the browser's built-in feature, which may not work on touch screens. The arrow buttons and Sort by time always work.
- Expense dates are not limited to the trip dates on purpose, since deposits are often paid early.
- No password reset, email verification, or account deletion.
- Lists are not paginated, and there is no file or photo upload.
- Development setup only: the Flask development server and a SQLite file. Not deployed.
- The "Booked" checkbox updates after the server answers, so it can lag on a slow connection.

## Ideas for Version 3

Deploy (PostgreSQL, a production server, HTTPS), live exchange rates, password reset by email,
per-person trip collaborators with edit rights, and map links for itinerary locations.

## Git workflow

The project is built in small commits. See `docs/GIT_GUIDE.md`. Each feature gets its own branch,
the tests pass before each commit, and `.env`, `.venv`, `node_modules` and `*.db` are never committed.
