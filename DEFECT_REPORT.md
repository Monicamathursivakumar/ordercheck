# OrderCheck Defect Report

**Status date:** 2026-12-24  
**Scope:** Issues from the OrderCheck quality-audit request. Pre-fix evidence
is retained in `qa/reports/before-fix/`.

| # | Finding | Severity | Status |
|---:|---|---|---|
| 1 | Simulator could recommend approval above the available department budget and did not report the shortfall before approval tiers. | High | Fixed; simulator and actual-order regression tests pass. |
| 2 | Purchase amount zero could receive automatic approval; malformed and negative amounts were inconsistently handled. | High | Fixed; backend, service and browser validation pass. |
| 3 | Simulator decimal input lost precision and currency display rounded fractional paise. | High | Fixed; integer-paise parser/formatter and decimal boundary tests pass. |
| 4 | Currency presentation differed across UI surfaces. | Medium | Fixed; shared Indian currency formatter is used by server templates and charts. |
| 5 | Seed catalogue used the misspelling “Accessorie” and implausible category prices/descriptions. | Medium | Fixed; 30 seeded products updated; all 62 historical item price snapshots and record counts unchanged. |
| 6 | A Manager could attempt a Pending Senior decision without the required senior-stage permission. | High | Fixed; backend rejects unauthorized actions and UI explains unavailable actions. |
| 7 | Policy page lacked a non-mutating policy simulation workflow. | Medium | Fixed; regression test verifies active policy and purchase records remain unchanged. |
| 8 | The Administrator QA dashboard route was unavailable and lacked evidence-backed metrics. | Medium | Fixed; opt-in local-only Administrator route reads actual reports and denies external/non-admin requests. |

## Evidence

- Pre-fix targeted reproduction: `qa/reports/before-fix/defect-reproduction.txt`
- Before-fix reports: `qa/reports/before-fix/`
- After-fix reports: `qa/reports/after-fix/`
- Regression mappings: `requirements_traceability.xlsx`

All regression and full-suite tests passed after correction. SQLite row-level
locking is not available; transaction-time re-evaluation is covered, but
multi-process concurrency guarantees remain outside the verified scope.
