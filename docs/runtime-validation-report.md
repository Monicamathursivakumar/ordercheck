# Runtime Validation Report

**Generated:** 2026-12-24T17:20:13+05:30
**Target:** repository root

## Summary

| Step | Status | Exit code | Details |
|---|---|---:|---|
| Startup/readiness | PASS | 0 | Local `/login` readiness probe returned HTTP 200; pytest also started its isolated ephemeral app servers. |
| Unit, API, database, business rules and integration | PASS | 0 | Included in the full run; no failures or skips. |
| Browser E2E | PASS | 0 | Six Selenium workflows passed using headless Chrome. |
| Full suite | PASS | 0 | 165 passed; 0 failed, errors, skipped or xfailed; 82.0% Python statement coverage. |

**Overall:** PASS — all requested automated test tiers completed with exit
code 0.

## Environment

```text
docker: UNAVAILABLE — docker executable is not installed; the app uses SQLite.
node: AVAILABLE — v24.13.1.
playwright: NOT SELECTED — the approved project strategy specifies Selenium.
browser: Selenium 4.55.0 + Chrome; Selenium Manager launch verified.
edge: NOT VERIFIED — Edge and headed execution were not run.
infra-tier: PRIMARY(SQLite) — isolated temporary SQLite database per test.
browser-tier: PRIMARY(Selenium) — six Chrome headless tests passed.
```

The application flows under test have no external database, broker, cache or
third-party service dependencies. Docker unavailability does not affect the
Selenium browser tier.

## Test evidence

Command:

```powershell
$env:ORDERCHECK_QA_REPORT_DIR = Join-Path (Get-Location) 'qa\reports\after-fix'
.venv\Scripts\python.exe run_tests.py -q --tb=short
```

- Exit code: 0
- JUnit total: 165; failures: 0; errors: 0; skipped: 0
- Pytest result: 165 passed
- Duration: 193.07 seconds
- Python statements: 1,032 / 1,258 covered (82.0%)
- Selenium UI: 6 passed, 0 failed
- JUnit: `qa/reports/after-fix/junit.xml`
- HTML results: `qa/reports/after-fix/pytest.html`
- Coverage: `qa/reports/after-fix/coverage/` and `coverage.json`
- Pre-fix evidence: `qa/reports/before-fix/`

Browser journeys cover authentication, catalogue search/cart, checkout and
persisted order status, manager approval, simulator precision, and simulator
invalid-input errors. Policy and QA-dashboard access/security checks use the
isolated Flask test client.

## Before/after defect evidence

The pre-fix full baseline was 106 passed and 6 strict xfails (exit code 0).
After adding the new regression cases but before production corrections, the
targeted reproduction run recorded 26 failed, 36 passed and 1 xfailed (exit
code 1). The raw output is retained in
`qa/reports/before-fix/defect-reproduction.txt`. After corrections, all 165
tests pass with no skips or xfails.

## Known validation gaps

- Edge and headed-browser execution remain unverified.
- Browser validation covers the critical workflows, not every page, viewport,
  accessibility requirement or browser variation.
- SQLite transaction-time re-evaluation is tested; multi-process locking and
  production concurrency behavior are not established.
- No performance, penetration or external-service integration tests were run.
