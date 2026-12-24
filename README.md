# OrderCheck

**IT procurement and purchase approvals, tested from checkout to final decision.**

OrderCheck is a Flask application for a fictional organisation. Employees request equipment, Managers review purchases, and Administrators configure approval policies. The application tracks the effects of each decision on department budgets and available stock.

[Try the live demo](https://ordercheck-six.vercel.app/login) · [Review the final test summary](./FINAL_TEST_SUMMARY.md) · [Inspect the test suite](./tests/) · [Run locally](#run-locally) · [Run the automated tests](#run-the-automated-tests)

> **Public demo:** Anyone can explore the Employee, Manager, and Administrator roles. Use fictional data only. Other visitors may see or change demo records. Data can disappear or differ between serverless instances. Use a local installation for repeatable tests.

[Sign-in screen](./login-light.png) · [Product catalogue in dark mode](./catalogue-dark.png) · [Alternate sign-in layout](./login-premium.png)

## Why I built it

I wanted to understand how a purchasing system handles exceptions. If a department has ₹50,000 left, should a ₹50,001 request go to a Manager or be blocked? What happens to reserved stock when a request is rejected?

[CDW's public description of its Purchase Authorization System](https://www.cdw.com/content/cdw/en/why-cdw/my-cdw-account/pas.html) inspired the project. OrderCheck is an independent portfolio project. Its policies, thresholds, and sample data are fictional; it is not affiliated with CDW.

## Quality assurance

The following figures are from the recorded local run on **December 24, 2026**:

| Measure | Recorded result |
|---|---:|
| Automated tests passed | **165** |
| Failed, errors, skipped, or xfailed | **0** |
| Python statement coverage | **82.0%** |
| Selenium/Chrome browser tests passed | **6** |

Statement coverage measures the share of executable Python statements exercised. It is not a measure of business-requirement coverage. See the [final test summary](./FINAL_TEST_SUMMARY.md) and [regression results](./REGRESSION_RESULTS.md) for the recorded evidence. Run the suite locally to measure your checkout.

| Test area | What it covers |
|---|---|
| Business rules | Approval thresholds, budget limits, duplicate orders, and split purchases |
| API | Request validation, response status, and resulting order state |
| Database | Order totals, inventory reservations, and budget balances |
| Integration | Checkout, approval decisions, and audit records |
| Browser | User journeys through the Flask interface using Selenium and Chrome |

**Review the evidence:** [Test strategy](./docs/test_strategy.md) · [Defect report](./DEFECT_REPORT.md) · [Requirements traceability matrix](./requirements_traceability.xlsx) · [QA progress](./QA_PROGRESS.md) · [Runtime validation report](./docs/runtime-validation-report.md)

### A boundary case to reproduce

An earlier simulator check showed a request of **₹35,80,571** against **₹35,80,570** in available budget. Under the budget-first rule, the expected result is to block the request and report the ₹1 shortfall—not recommend an approval tier.

To explore the same boundary with another dataset, note the current available balance and simulate a request exactly ₹1 higher. Confirm the shortfall and verify that simulation leaves the budget, stock, and order count unchanged. Test the actual checkout path separately in an isolated local database.

### Approval scenarios

These examples assume sufficient budget and stock, a low risk score, and no duplicate or split-purchase flag. The active policy or an escalation flag can change the result.

| Purchase amount or condition | Expected decision |
|---|---|
| ₹49,999 | Eligible for automatic approval |
| ₹50,000 | Eligible for automatic approval |
| ₹50,001 | Manager review |
| ₹99,999 | Manager review |
| ₹1,00,000 | Manager review |
| ₹1,00,001 | Manager review followed by senior approval |
| Available budget exceeded by ₹1 | Block before approval thresholds |
| Potential split detected for an otherwise auto-eligible request | Manager review |
| Requester attempts to approve their own order | Deny the action |

Check the active policy version before comparing results. See [business rules](./docs/business_rules.md).

## Explore the live application

1. **Employee:** Open the [live demo](https://ordercheck-six.vercel.app/login), select Employee, and review the available budget. Open the purchase simulator and compare ₹50,000 with ₹50,001 when the budget allows both scenarios.
2. **Employee:** Choose an in-stock item, add it to the cart, and review the projected balance. To try approvals, submit a fictional request within budget that requires review. Note its reference.
3. **Manager:** Sign out or use a separate browser profile. Select Manager, locate the eligible request, review its amount, risk indicators, and justification, then approve or reject it with a reason.
4. **Administrator:** Inspect analytics, policy administration, and audit history. A request above the senior threshold requires an eligible Administrator for the senior stage.
5. **Employee:** Reopen the request and compare its status, timeline, and budget impact with the decision.

Submitting, approving, or rejecting requests changes shared demo data. Use fictional data only. For repeatable end-to-end tests, use a fresh local database.

### Live availability

Read-only HTTP smoke checks were recorded on **December 24, 2026**:

| Request | Observed result |
|---|---|
| `GET /login` | **PASS** — HTTP 200 |
| `GET /` while signed out | **PASS** — redirected to sign-in |
| `GET /demo/employee` | **PASS** — redirected to the dashboard |
| `GET /demo/manager` | **PASS** — redirected to the dashboard |
| `GET /demo/administrator` | **PASS** — redirected to the dashboard |

These checks establish availability and demo-login routing only. They do not establish that a complete purchase and approval workflow passed on Vercel.

## Implementation

| Layer | Technology and responsibility |
|---|---|
| Interface | Jinja2, HTML, CSS, and JavaScript for the catalogue, cart, dashboards, and simulator |
| Application | Python, Flask, Flask-Login, and Flask-WTF for sessions, role-based workflows, JSON endpoints, and CSRF-protected forms |
| Storage | Flask-SQLAlchemy and SQLite for orders, approvals, budgets, stock, and audit history |
| Testing | pytest, pytest-cov, pytest-html, Requests, and Selenium |

- **Money:** The server calculates totals in integer paise and displays amounts in Indian rupees.
- **Reservations:** Budget and stock are reserved while a request awaits a decision.
- **Risk indicators:** Rules flag similar orders and possible split purchases for review; a reviewer decides on further action.
- **Traceability:** Order history and audit records help reviewers reconstruct decisions. Policy simulation lets Administrators explore proposed changes.

[Architecture](./docs/architecture.md) · [Application inventory](./docs/application_inventory.md) · [Database schema](./docs/database_schema.md) · [API documentation](./docs/api_documentation.md)

## Run locally

Install Git and Python with pip and virtual-environment support. Python 3.14 is the configured Vercel runtime. Install Chrome to run the Selenium browser tests.

### Windows PowerShell

```powershell
git clone https://github.com/Monicamathursivakumar/ordercheck.git
Set-Location ordercheck
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force instance | Out-Null
.\.venv\Scripts\python.exe scripts\seed_data.py
.\.venv\Scripts\python.exe run.py
```

### macOS and Linux

```bash
git clone https://github.com/Monicamathursivakumar/ordercheck.git
cd ordercheck
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
mkdir -p instance
.venv/bin/python scripts/seed_data.py
.venv/bin/python run.py
```

Open [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login). The seed script leaves an existing database unchanged when users already exist. Stop the server with **Ctrl+C**.

### Local demo accounts

Choose a role on the sign-in page or use the seeded credentials:

| Role | Local email |
|---|---|
| Employee | `employee@ordercheck.local` |
| Manager | `manager@ordercheck.local` |
| Administrator | `administrator@ordercheck.local` |

All three use the sample password `OrderCheck123!`. These credentials are for fictional local accounts only.

## Run the automated tests

Use the virtual environment created above. Selenium Manager resolves the Chrome driver and may need network access on the first run.

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe run_tests.py -q
```

**macOS and Linux**

```bash
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python run_tests.py -q
```

Generated reports are written under `qa/reports/`; browser evidence is written under `qa/screenshots/`. Compare failures, errors, and skipped tests separately when reviewing runs.

### Local QA dashboard

Enable the dashboard in the same terminal used to start Flask.

**Windows PowerShell**

```powershell
$env:ORDERCHECK_QA_DASHBOARD = "1"
.\.venv\Scripts\python.exe run.py
```

**macOS and Linux**

```bash
ORDERCHECK_QA_DASHBOARD=1 .venv/bin/python run.py
```

Sign in locally as Administrator and open [http://127.0.0.1:5000/qa-dashboard](http://127.0.0.1:5000/qa-dashboard). This route is restricted to local Administrator requests and is intentionally unavailable on the public deployment.

## Configuration and deployment

| Environment variable | Purpose |
|---|---|
| `SECRET_KEY` | Required on Vercel. Configure it privately in the hosting environment. The development fallback is for local use only. |
| `DATABASE_URL` | Optional database connection URL. Local default: `instance/ordercheck.db`. Vercel default: temporary SQLite storage at `/tmp/ordercheck.db`. |
| `ORDERCHECK_DEMO_LOGIN` | Set to `1` to enable role selection. Enabled by default locally; explicitly enabled for the public demo. |
| `ORDERCHECK_QA_DASHBOARD` | Set to `1` for local Administrator access to QA results. Keep disabled on public deployments. |

Vercel deploys from `main` using the Flask function entrypoint [`api/index.py`](./api/index.py). The public installation is a demonstration environment: its temporary SQLite database can reset or differ between instances. Persistent production use requires durable storage, private credentials, and removal of public demo access.

## Documentation

- [Test strategy](./docs/test_strategy.md)
- [Runtime validation report](./docs/runtime-validation-report.md)
- [Architecture](./docs/architecture.md)
- [Application inventory](./docs/application_inventory.md)
- [Business rules](./docs/business_rules.md)
- [Database schema](./docs/database_schema.md)
- [API documentation](./docs/api_documentation.md)
