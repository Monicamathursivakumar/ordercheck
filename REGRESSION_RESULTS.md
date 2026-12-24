# Regression Results

**Run date:** 2026-12-24

| Stage | Command/scope | Exit code | Result |
|---|---|---:|---|
| Existing pre-fix full baseline | `.venv\Scripts\python.exe run_tests.py -q --tb=short` | 0 | 106 passed, 6 strict xfails |
| Added regression reproduction before production changes | Targeted budget, currency, simulator API, order integrity, approval, policy/dashboard and Selenium cases | 1 | 26 failed, 36 passed, 1 xfailed |
| Corrected full suite | `.venv\Scripts\python.exe run_tests.py -q --tb=short` with after-fix report directory | 0 | 165 passed, 0 failed/errors/skips/xfails |

The pre-fix reproduction output and reports are preserved at
`qa/reports/before-fix/`; final machine-readable output is at
`qa/reports/after-fix/`. These runs have different test counts because new
focused regressions were added after the original baseline. The final run
executed all current tests, including all six Selenium browser tests.

## Key regression coverage

- Budget: below, exact, one paise and one rupee above; high-risk over-budget
  simulation; order-service budget recheck before writes.
- Amounts: zero, negative, missing, empty, malformed and fractional paise.
- Decimal thresholds: ₹49,999.99; ₹50,000.00; ₹50,000.01; ₹99,999.99;
  ₹1,00,000.00; ₹1,00,000.01.
- Approval: Manager cannot approve/reject Pending Senior; distinct
  Administrator stage, active policy threshold and pending-state requirements.
- Policy sandbox: actual historical-order replay without activating the
  proposal or modifying historical purchases.
- Catalogue: deterministic seed refresh while preserving historical item
  prices.
- QA dashboard: actual report labels, role/host restrictions and local-only
  access.

## Measured final coverage

Python statement coverage: **82.0% (1,032 of 1,258 statements)**. This is code
coverage and is not the same metric as requirement coverage; requirement
mapping is in `requirements_traceability.xlsx`.
