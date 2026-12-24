# OrderCheck

OrderCheck is a Flask procurement demo for browsing a product catalogue, submitting purchase requests, and reviewing role-based approval workflows.

**Live demo:** [ordercheck-six.vercel.app](https://ordercheck-six.vercel.app/login)<br>
**Source:** [github.com/Monicamathursivakumar/ordercheck](https://github.com/Monicamathursivakumar/ordercheck)

> **Demo only:** The public Vercel deployment provides shared Employee, Manager, and Administrator demo access. Its sample database is temporary and can be changed by visitors or reset when a serverless instance restarts. Do not enter real or sensitive information.

## Features

- Role-specific experiences for Employees, Managers, and Administrators
- Product catalogue, cart, and purchase request checkout
- Multi-stage purchase approvals with budget and inventory reservations
- Integer-paise calculations for purchase amounts and INR formatting
- Rule-based risk scoring and duplicate/split-purchase indicators
- Policy simulation, analytics, notifications, and audit history
- JSON API for authentication, catalogue, cart, orders, simulation, and analytics
- CSRF-protected HTML forms and role-scoped access controls

## Screenshots

![OrderCheck procurement analytics](./analytics-light.png)

More screenshots: [login](./login-light.png), [catalogue](./catalogue-dark.png), and [alternate login theme](./login-premium.png).

## Technology

- Python, Flask, Flask-Login, Flask-SQLAlchemy, and Flask-WTF
- SQLite and SQLAlchemy
- Jinja templates and vanilla JavaScript
- pytest, pytest-cov, pytest-html, Requests, and Selenium for validation

## Run locally on Windows

Python 3.14 is the configured Vercel runtime. From PowerShell:

```powershell
git clone https://github.com/Monicamathursivakumar/ordercheck.git
Set-Location ordercheck
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force instance | Out-Null
.\.venv\Scripts\python.exe scripts\seed_data.py
.\.venv\Scripts\python.exe run.py
```

Open [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login). The seed step is safe to rerun; it leaves a database that already has users unchanged.

### Demo accounts

The login page also has Employee, Manager, and Administrator demo buttons. For manual sign-in, the seeded accounts are:

| Role | Email |
|---|---|
| Employee | `employee@ordercheck.local` |
| Manager | `manager@ordercheck.local` |
| Administrator | `administrator@ordercheck.local` |

All three use the demo password `OrderCheck123!`. These are shared sample accounts, not production credentials.

### macOS and Linux

```bash
git clone https://github.com/Monicamathursivakumar/ordercheck.git
cd ordercheck
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p instance
python scripts/seed_data.py
python run.py
```

## Tests

Install the test dependencies and run the full suite:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe run_tests.py -q
```

The suite covers unit rules, API behavior, database integrity, business workflows, integration flows, and Selenium browser journeys. Selenium browser tests require Chrome; Selenium Manager resolves the driver. Reports are written under `qa\reports\` and screenshots under `qa\screenshots\`.

## Configuration

Configuration is read from environment variables:

| Variable | Behavior |
|---|---|
| `SECRET_KEY` | Required on Vercel. Set a strong secret in the hosting provider; never commit it. Local development falls back to a development-only key. |
| `DATABASE_URL` | Optional SQLAlchemy database URL. Local default is `instance/ordercheck.db`; Vercel defaults to temporary SQLite at `/tmp/ordercheck.db`. |
| `ORDERCHECK_DEMO_LOGIN` | Enables the role-based demo routes when set to `1`. Defaults on locally and off on Vercel. |
| `ORDERCHECK_QA_DASHBOARD` | Enables the QA dashboard when set to `1`; the dashboard is intended for local administrator use only. |

To enable the QA dashboard in local PowerShell, set `$env:ORDERCHECK_QA_DASHBOARD="1"` before starting the app, then visit `/qa-dashboard` as an Administrator.

## Vercel deployment

The Flask function entrypoint is [`api/index.py`](./api/index.py). The project is connected to GitHub and deploys from `main`. The Vercel project sets `SECRET_KEY` privately and enables `ORDERCHECK_DEMO_LOGIN=1`; the function seeds fictional sample data on startup.

Vercel's `/tmp` SQLite database is **not durable or shared production storage**. Data may reset or differ between serverless instances. This deployment is for demonstration only; persistent production use requires a durable database and appropriate database driver/configuration.

## Project documentation

- [Architecture](./docs/architecture.md)
- [Application inventory](./docs/application_inventory.md)
- [Business rules](./docs/business_rules.md)
- [Database schema](./docs/database_schema.md)
- [API documentation](./docs/api_documentation.md)
- [Test strategy](./docs/test_strategy.md)
- [Runtime validation report](./docs/runtime-validation-report.md)
