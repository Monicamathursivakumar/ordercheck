# OrderCheck Test Strategy

## Application type and critical journeys

OrderCheck is a server-rendered Flask/Jinja application with JSON endpoints and
client-side JavaScript.

1. Employee authenticates, adds an available product, submits a justified
   purchase, and reads the persisted request.
2. A request above the automatic limit reserves budget and inventory; an
   eligible reviewer approves or rejects it and the resulting records and
   balances are verified.
3. A high-value request goes through manager and senior stages without
   permitting one manager to complete both.
4. Invalid quantity, unavailable stock, insufficient budget, invalid state or
   duplicate idempotency key is rejected without unintended writes.
5. An authenticated user previews a simulated purchase and the test verifies
   that orders, inventory and budget are unchanged.

## Primary validation stack

- Unit rules: pytest and explicit policy objects.
- Application integration: Flask test client with CSRF enabled for HTML
  requests.
- API: Requests against an ephemeral local server, using the real session
  cookie behavior and isolated SQLite fixture.
- Database: SQLAlchemy queries against a unique temporary SQLite file.
- Browser: Selenium WebDriver (required by the project specification), using
  Selenium Manager and Chrome/Edge where available.

The application has no external databases, brokers, caches, file stores or
third-party service dependencies in these flows. SQLite is the real persistence
engine under test, not a mock. There is no Docker dependency in the local test
stack. Selenium does not require Node.js; Node availability does not change the
selected browser tier.

## Environment and known gaps

Docker is unavailable (CLI not installed); no infrastructure fallback is
needed because the app itself uses SQLite. Python 3.14.3 and Node.js v24.13.1
are available. Selenium, pytest and report dependencies are declared in
`requirements-test.txt` and installed in the project virtual environment.
Selenium Manager successfully launched Chrome for the browser suite. Edge and
headed mode are configurable but were not exercised in the recorded run.

Known API boundaries are listed in `application_inventory.md`: order creation
and approval are HTML form workflows, not JSON endpoints. SQLite tests verify
transaction-time budget re-evaluation but do not prove multi-process locking.
The budget, approval-stage, inactive-product and active-policy discrepancies
identified before correction have focused regression coverage.

## Data, fixtures and execution

Fixtures use QA-only users and products and a per-test temporary SQLite
database. HTTP tests start the app on an ephemeral local port and use Requests
sessions. Database invariants are checked by reading persisted models after
each operation. Tests do not depend on the existing demo seed. Any time-sensitive
duplicate/split test controls the service clock and inserts orders at explicitly
defined instants. The standalone catalogue refresh is explicitly limited to
recognized seeded product fields and preserves historical item snapshots.

Every coding task that changes a tested route or service should run the narrow
unit/integration selection and the complete regression command before it is
considered complete. Reports must include actual command exit code, collected, passed, failed and
skipped tests, plus measured Python coverage. Selenium coverage and manual
execution status are reported separately. The opt-in quality dashboard reads
the same JUnit and coverage reports and is restricted to local Administrator
requests.

## Browser execution

The Selenium fixture starts the app on an ephemeral local Werkzeug server and
uses the isolated SQLite database. Run the browser suite with:

```powershell
.venv\Scripts\python.exe -m pytest tests\ui -q
```

Chrome is the default; use `--browser edge` to select Edge and `--headed` to
show the browser. On call-phase failures, the fixture saves a screenshot under
`qa/screenshots/`, clears visible email/password values first, and writes a
sidecar containing only the test id, URL path and visible error messages.
Page Objects disable reveal transitions for deterministic interaction; this
does not change application source or production styling.

Latest browser evidence: four Chrome tests passed, covering login failure and
success, catalogue search and cart persistence, checkout and order persistence,
manager approval, and simulator behavior without database changes. See
`docs/runtime-validation-report.md` for the run verdict and remaining gaps.
