# Final Test Summary

**Run date:** 2026-12-24  
**Command:** `.venv\Scripts\python.exe run_tests.py -q --tb=short`  
**Exit code:** 0

## Results

| Metric | Result |
|---|---:|
| Tests collected | 165 |
| Passed | 165 |
| Failed | 0 |
| Errors | 0 |
| Skipped / xfailed | 0 |
| Elapsed time | 193.07 s |
| Python statement coverage | 82.0% (1,032 / 1,258) |
| Selenium browser tests | 6 passed |

The full command included unit, API, database, business-rule, integration and
Selenium tests. It used isolated temporary SQLite databases. The local demo
catalogue was updated separately; record counts were unchanged and all 62
historical purchase-item prices remained unchanged.

## Evidence files

- `qa/reports/after-fix/junit.xml`
- `qa/reports/after-fix/pytest.html`
- `qa/reports/after-fix/coverage.json`
- `qa/reports/after-fix/coverage/`
- `qa/reports/before-fix/defect-reproduction.txt`
- `docs/runtime-validation-report.md`

## Environment and unexecuted checks

- Docker was not installed; SQLite is the application's own persistence
  backend and no container dependency was needed.
- Node.js 24.13.1 was available. Selenium is the browser framework specified
  by this project's strategy; Playwright was not selected.
- Chrome headless was run; Edge and headed mode were not run.
- Performance, penetration testing, accessibility conformance, production
  database concurrency, and external service integrations were not tested.
