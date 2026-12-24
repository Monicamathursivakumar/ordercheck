# OrderCheck QA Progress

## Completed audit and corrections

- Captured the existing full-suite baseline and preserved reports before any
  production correction. Added regression tests and reproduced the defects
  before changing application code.
- Enforced BR-04 budget shortfall before approval/risk tiers in both simulation
  and purchase submission, with a second budget evaluation before persistence.
- Required positive purchase values; added strict simulator input validation
  and exact rupees-to-paise parsing and Indian currency formatting.
- Corrected approval-stage authorization, active-policy threshold lookup,
  pending-state checks and rejection-stage recording.
- Added a policy sandbox that replays real historical orders without writing
  policies or purchase records.
- Added an opt-in, local-only Administrator QA dashboard backed by real JUnit
  and coverage artifacts.
- Added an idempotent catalogue update for seeded products. Updated 30 local
  catalogue entries without changing any of 62 historical order-item snapshots
  or the database record counts.
- Updated application inventory, test strategy and local setup instructions.

## Final validation

Run on 2026-12-24:

```powershell
$env:ORDERCHECK_QA_REPORT_DIR = Join-Path (Get-Location) 'qa\reports\after-fix'
.venv\Scripts\python.exe run_tests.py -q --tb=short
```

- Exit code: **0**
- Total: **165**
- Passed: **165**
- Failed, errors, skipped and xfailed: **0**
- Runtime: **193.07 seconds**
- Python statement coverage: **82.0%** (1,032 / 1,258 statements)
- Selenium/Chrome browser tests: **6 passed**
- JUnit, HTML and coverage evidence: `qa/reports/after-fix/`
- Reproduced pre-fix failures remain under `qa/reports/before-fix/`.

The run includes unit, API, database, business-rule, application integration,
and Selenium browser tests. The isolated test databases do not use the default
demo database.

## Environment and remaining gaps

- Docker is unavailable; no Docker-managed dependency is required because the
  app uses SQLite.
- Node.js 24.13.1 is available. Selenium is the browser stack specified by the
  project test strategy; Chrome headless was exercised. Edge/headed mode was
  not run.
- The test suite does not establish multi-process SQLite locking guarantees,
  performance, penetration-test coverage, or accessibility conformance.
- The QA dashboard requires `ORDERCHECK_QA_DASHBOARD=1`, a local loopback
  request and an Administrator account. It is disabled by default.

## Deliverables

- `DEFECT_REPORT.md`
- `FINAL_TEST_SUMMARY.md`
- `REGRESSION_RESULTS.md`
- `requirements_traceability.xlsx`
- `docs/runtime-validation-report.md`
