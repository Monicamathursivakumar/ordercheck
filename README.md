# OrderCheck

**A procurement and purchase-authorization demo built with Flask.** Browse a fictional product catalogue, submit purchase requests, and explore budget-aware, role-based approval workflows.

[Open the live demo](https://ordercheck-six.vercel.app/login) · [View the source on GitHub](https://github.com/Monicamathursivakumar/ordercheck)

> **Public demo notice:** Employee, Manager, and Administrator demo access is available to anyone. Accounts and data are shared, fictional, temporary, and may be changed or reset at any time. Never enter real personal, business, or confidential information.

## Contents

- [Highlights](#highlights)
- [Live demo and testing](#live-demo-and-testing)
- [Screenshots](#screenshots)
- [Run locally](#run-locally)
- [Demo accounts](#demo-accounts)
- [Automated tests](#automated-tests)
- [Configuration and deployment](#configuration-and-deployment)
- [Documentation](#documentation)

## Highlights

- Employee, Manager, and Administrator dashboards with role-scoped access
- Product catalogue, cart, and purchase-request checkout
- Multi-stage approvals with budget and inventory reservations
- Integer-paise purchase calculations and INR formatting
- Rule-based risk scoring, duplicate/split-purchase indicators, and audit history
- Policy simulation, analytics, notifications, and a JSON API
- CSRF-protected HTML forms and automated tests across business rules, API, database, integration, and browser flows

## Live demo and testing

**Live application:** [https://ordercheck-six.vercel.app/login](https://ordercheck-six.vercel.app/login)

### Live availability smoke check

Read-only HTTP smoke checks were run on **December 24, 2026**:

| Check | Result |
|---|---|
| `GET /login` | **PASS** — HTTP 200 |
| `GET /` while signed out | **PASS** — redirected to the login page |
| `GET /demo/employee` | **PASS** — redirected to the dashboard |
| `GET /demo/manager` | **PASS** — redirected to the dashboard |
| `GET /demo/administrator` | **PASS** — redirected to the dashboard |

These checks verify public availability and demo-login routing only. They are not a claim that every browser workflow or data-persistence scenario has been tested against Vercel.

### Manual live workflow

1. Open the [live login page](https://ordercheck-six.vercel.app/login) and choose **Employee**.
2. Browse the catalogue, add a fictional product to the cart, and submit a request with a fictional justification.
3. Open a separate browser session or sign out, then choose **Manager** and visit the approval queue. Review an eligible pending request and approve it or reject it with a reason.
4. Return to the Employee role and inspect the request in the order list. Its status and history should reflect the decision. Lower-value requests may be automatically approved according to the active policy.
5. Choose **Administrator** to explore analytics, catalogue and policy administration, and the audit page.

Submitting or deciding on a request changes shared demonstration data. Keep any test data fictional; it may be visible to other visitors or disappear when the serverless instance restarts.

## Screenshots

![OrderCheck procurement analytics](./analytics-light.png)

Additional views: [login](./login-light.png), [catalogue](./catalogue-dark.png), and [alternate login theme](./login-premium.png).

## Technology

- Python 3.14 runtime, Flask, Flask-Login, Flask-SQLAlchemy, and Flask-WTF
- SQLAlchemy and SQLite
- Jinja templates and vanilla JavaScript
- pytest, pytest-cov, pytest-html, Requests, and Selenium

## Run locally

### Windows (PowerShell)

```powershell
git clone https://github.com/Monicamathursivakumar/ordercheck.git
Set-Location ordercheck
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force instance | Out-Null
.\.venv\Scripts\python.exe scripts\seed_data.py
.\.venv\Scripts\python.exe run.py
```

Open [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login). The seed script is safe to rerun; if users already exist, it leaves the database unchanged.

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

## Demo accounts

The local seed script creates these manual sign-in accounts:

| Role | Email |
|---|---|
| Employee | `employee@ordercheck.local` |
| Manager | `manager@ordercheck.local` |
| Administrator | `administrator@ordercheck.local` |

All use the sample password `OrderCheck123!`. The login page also provides role-based demo buttons. These credentials are for fictional demonstration data only.

## Automated tests

On Windows, install the test dependencies and run the project test suite:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe run_tests.py -q
```

The suite covers business rules, API behavior, database integrity, integration workflows, and Selenium browser journeys. Browser tests require Chrome; Selenium Manager resolves the driver. Test reports are written under `qa\reports\` and screenshots under `qa\screenshots\`.

## Configuration and deployment

Configuration is read from environment variables:

| Variable | Description |
|---|---|
| `SECRET_KEY` | Required on Vercel. Configure a strong secret in the hosting provider; never commit it. Local development has a development-only fallback. |
| `DATABASE_URL` | Optional SQLAlchemy database URL. Local default: `instance/ordercheck.db`. Vercel default: temporary `/tmp/ordercheck.db`. |
| `ORDERCHECK_DEMO_LOGIN` | Set to `1` to enable role-based demo login. Defaults to enabled locally and disabled on Vercel. |
| `ORDERCHECK_QA_DASHBOARD` | Set to `1` to enable the QA dashboard. It is restricted to local Administrator requests. |

To enable the QA dashboard during local PowerShell development, set `$env:ORDERCHECK_QA_DASHBOARD="1"` before starting the app, then visit `/qa-dashboard` as an Administrator.

The Vercel function entrypoint is [`api/index.py`](./api/index.py). The Vercel project is connected to this repository and deploys from `main`. Its `SECRET_KEY` is configured privately, and demo login is enabled for the public preview.

**Deployment limitation:** Vercel's `/tmp` SQLite storage is not durable or shared production storage. Data can reset or differ between serverless instances. This deployment is for demonstration only; production use requires durable database infrastructure and appropriate configuration.

## Documentation

- [Architecture](./docs/architecture.md)
- [Application inventory](./docs/application_inventory.md)
- [Business rules](./docs/business_rules.md)
- [Database schema](./docs/database_schema.md)
- [API documentation](./docs/api_documentation.md)
- [Test strategy](./docs/test_strategy.md)
- [Runtime validation report](./docs/runtime-validation-report.md)
