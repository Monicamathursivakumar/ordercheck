# OrderCheck Software Test Plan

## Introduction and objectives

This plan establishes repeatable quality checks for the local OrderCheck Flask
procurement application. Testing should find defects in authentication, role
boundaries, ordering, approvals, stock and budget accounting, analytics, and
data persistence without touching the demonstration database.

Objectives:

- Exercise documented purchase and approval rules at their boundaries.
- Verify UI/API behavior against actual implemented routes.
- Verify database writes and absence of writes after rejected actions.
- Produce reports from real test runs; never infer results from file presence.
- Keep tests deterministic, isolated, and safe to run repeatedly on Windows.

## Scope

### In scope

Authentication and role access; catalogue and product availability; cart
operations and checkout; automatic, manager and senior approval; rejection and
cancellation; budget and inventory reservations; duplicate/split indicators;
simulator behavior; analytics, CSV and persistence; audit and notification
records; and responsive browser workflows where supported.

### Outside scope

Public CDW services, production deployments, external payment or procurement
systems, destructive operations against the normal demo database, and features
not implemented in the source inventory. Missing API routes are recorded as
gaps rather than simulated as if they existed.

## Method and test levels

1. **Unit:** pure approval decisions and model calculations using explicit
   policy inputs.
2. **API/integration:** Python Requests against an ephemeral local Werkzeug
   server and Flask's test client for HTML/CSRF and workflow integration.
3. **Database:** SQLAlchemy read-back and invariants against a per-test
   temporary SQLite file.
4. **Browser:** Selenium WebDriver with Selenium Manager and explicit waits;
   Chrome is available on the current Windows host, and Edge is also installed.
5. **Manual/regression:** documented cases are initially `Not Run`; status
   changes only after a human executes and records evidence.

## Environment and tools

- Python 3.14.3 and the existing `.venv`.
- Flask application factory with a unique SQLite database under pytest's
  temporary directory for each test.
- pytest, pytest-cov, pytest-html, Requests, Selenium and OpenPyXL, listed in
  `requirements-test.txt`.
- Selenium Manager resolves the browser driver; no separate driver manager is
  required.
- Local-only server binds to an ephemeral `127.0.0.1` port.
- The application has no required Docker service; Docker CLI is unavailable on
  this host. SQLite is the application's own persistence engine.
- Node.js is present, but Playwright is not selected because the project brief
  explicitly mandates Selenium WebDriver.

## Data and isolation

Fixtures create fictional users, roles, departments, products, budgets and a
known default policy. Each test app uses its own temporary database file and
separate Flask session. Tests never run `scripts/seed_data.py`, never reset
`instance/ordercheck.db`, and never depend on existing demo records. API server
fixtures bind to a random local port and stop during teardown. Time-window tests
set the relevant service clock explicitly with pytest monkeypatch.

## Features, assumptions and risks

The test scope follows `application_inventory.md` and `business_rules.md`.
Financial values are integer paise. The default policy auto-approval limit is
5,000,000 paise and senior limit is 10,000,000 paise. Approval/rejection and
checkout forms use CSRF tokens; tests keep CSRF enabled and submit tokens.

Key risks include policy logic that is hard-coded in a route, untested
concurrency around final-stock reservations, and routes that do not exist for
order creation/approval APIs. These are reported rather than worked around by
weakening assertions.

## Entry and exit criteria

**Entry:** source inventory reviewed; an isolated test database can be created;
test dependencies are installed; no test command targets the demonstration DB.

**Exit:** all in-scope tests have been executed and counts reported; failures
are classified as application defects, test issues or environment blocks;
coverage and requirement mapping are reported as distinct measurements; no
unexecuted manual case is marked passed.

## Automation and regression strategy

Run the complete suite with `python run_tests.py`. During development, narrow
selection can use pytest markers and test paths. Test reports include actual
JUnit results, HTML results, and measured Python coverage. Selenium is a
separate `ui` marker so non-browser regression remains runnable when no browser
is available; UI tests must not silently turn into passes when blocked.

## Defect process and deliverables

For each reproducible failure, retain test output and database/browser evidence,
record the failing expectation and actual result, identify the owning route or
service, and link it from the execution report. Test assertions are not changed
to hide an application discrepancy. Deliverables include this plan, the
application inventory, fixture/test code, boundary data, machine-readable test
results, and an updated `QA_PROGRESS.md`.

## Limitations

SQLite tests verify the application's configured database but do not prove
multi-process transactional safety under concurrent production traffic. The
current suite does not establish performance or penetration-test coverage.
Requirement coverage and Python statement coverage must not be presented as
equivalent metrics.
