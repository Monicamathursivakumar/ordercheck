# OrderCheck

OrderCheck is a local enterprise IT procurement and purchase-authorisation portfolio application built with Flask, SQLite, SQLAlchemy, Jinja2 and vanilla JavaScript.

## Features

- Employee, manager and administrator workflows
- Catalogue, cart, wishlist-ready data model and purchase requests
- Server-calculated paise-based totals
- Automatic, manager and senior approval decisions
- Budget and inventory reservations
- Duplicate and split-purchase indicators
- Explainable rule-based risk scoring
- Policy sandbox, audit logs, analytics and local insights
- Repeatable demonstration data and stable test selectors

## Windows setup

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python scripts\seed_data.py
python run.py
```

Open http://127.0.0.1:5000/login.

To refresh only the known seeded catalogue products in an existing local
database, run `python scripts\update_catalogue_seed.py`. This update changes
catalogue names, descriptions and current prices only; historical order-item
prices are retained.

The quality dashboard is disabled by default. To enable it in a local
development session, set `$env:ORDERCHECK_QA_DASHBOARD="1"` before starting
the app. Sign in as an Administrator and open
http://127.0.0.1:5000/qa-dashboard. The route and evidence are restricted to
local administrator requests.

## Demo accounts

The login page provides demonstration links for Employee, Manager and Administrator. Seeded credentials use:

- employee@ordercheck.local
- manager@ordercheck.local
- administrator@ordercheck.local
- Password: `OrderCheck123!`

These shared accounts are for demonstration only. Anyone who can access the
public Vercel demo can use all three roles, including Administrator. The demo
database is temporary; never enter real data.

## Verification

```powershell
python run_tests.py -q
```

See `docs/` for business rules, API documentation, database schema, architecture and testing readiness.

## Vercel demo deployment

Vercel serves the Flask app from `api/index.py`. Set a strong `SECRET_KEY` and
`ORDERCHECK_DEMO_LOGIN=1` in the Vercel project environment. The app seeds its
fictional demonstration data when the Vercel function starts. The default
database is SQLite under `/tmp`, so changes are temporary and can be reset when
Vercel restarts the function. All demo roles, including Administrator, are
public; do not use real or persistent purchase records. Configure a managed
database through `DATABASE_URL` before using the app for persistent data.
