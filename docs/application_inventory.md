# OrderCheck Application Inventory

## Purpose and inspection scope

This inventory describes the checked-in Flask application, its routes, models,
business services, existing tests and selectors. It is based on source files and
the documented rules in [business_rules.md](./business_rules.md) and
[api_documentation.md](./api_documentation.md). It does not assume an endpoint
exists just because a workflow is described in prose.

## Application structure

| Area | Evidence | Status |
|---|---|---|
| Flask application factory | `app/__init__.py`, `create_app` | Implemented |
| Configuration | `config.py`, environment variables `DATABASE_URL`, `SECRET_KEY`, `ORDERCHECK_DEMO_LOGIN` and `ORDERCHECK_QA_DASHBOARD` | Implemented; QA dashboard is opt-in and local-only |
| Persistence | `app/models/core.py`, SQLAlchemy models | Implemented; SQLite is used by the application |
| Authentication | `app/routes/auth.py`, Flask-Login | Implemented; demo login can be disabled by configuration |
| Roles | `Role`, `User`, route-level checks | Employee, Manager and Administrator are implemented |
| Purchase creation | `app/routes/cart.py`, `app/services/order_service.py` | Implemented through cart checkout |
| Approval rules | `app/services/approval_service.py`, `app/routes/approvals.py` | Implemented; budget is checked before approval tiers and reviewer stage is enforced |
| Inventory and budgets | `Product`, `DepartmentBudget`, reservation models and order/approval services | Implemented |
| Risk, duplicate and split indicators | `app/services/approval_service.py`, `app/services/order_service.py` | Implemented as rule-based checks; no separate public scoring API |
| Analytics and CSV | `app/routes/main.py`, `app/routes/api.py` | Implemented |
| Notifications and audit history | `Notification`, `AuditLog`, order/approval/cancellation routes | Implemented for the reviewed flows |
| Policy management | `app/routes/admin.py`, `app/services/policy_simulation.py`, `PurchasePolicy` | Admin activation and non-persistent historical simulation are implemented |
| Quality dashboard | `app/routes/qa_dashboard.py`, `ORDERCHECK_QA_DASHBOARD` | Opt-in; restricted to local Administrator requests and reads actual test artifacts |
| Automated testing | `tests/`, `pytest.ini`, `run_tests.py` | Isolated Pytest unit, API, database, business-rule, integration and Selenium suites |

## Route and API inventory

### HTML routes

| Route | Behavior | Testability |
|---|---|---|
| `GET/POST /login` | Password login | Flask test client and browser |
| `GET /demo/<role>` | Local demo-account login | Implemented; depends on seeded account and honors `DEMO_LOGIN_ENABLED`. |
| `GET /logout` | Logout | Implemented |
| `GET /` | Role-scoped dashboard | Implemented |
| `GET /products`, `GET /products/<id>` | Catalogue and product detail | Implemented |
| `GET /cart` | Read cart | Implemented |
| `POST /cart/checkout` | Create a purchase from the current cart | Implemented; HTML form with CSRF |
| `GET /orders`, `GET /orders/<id>` | Role-scoped order list and detail | Implemented |
| `POST /orders/<id>/cancel` | Requester cancellation | Implemented; HTML form with CSRF |
| `GET /approvals`, `POST /approvals/<id>/<action>` | Approval queue and manager/admin decisions | Implemented; HTML forms with CSRF |
| `GET /budget`, `GET /analytics`, `GET /analytics/export.csv` | Budget, analytics and CSV | Implemented |
| `GET/POST /simulator`, `GET/POST /insights` | Decision simulation and insights | Implemented |
| `GET /notifications`, `POST /notifications/read` | Notifications and read state | Implemented |
| `/admin/products`, `/admin/policies`, `/admin/audit` | Admin catalogue, policy and audit pages | Implemented; policies include a read-only historical simulation |
| `GET /qa-dashboard` | Pytest quality metrics and regression history | Requires opt-in flag, Administrator role, and loopback host/client |
| `GET /qa-dashboard/screenshots/<filename>` | Sanitized Selenium failure image | Same local Administrator guard; PNG filenames only |

### JSON API routes

| Method and route | Authentication | Behavior |
|---|---|---|
| `POST /api/auth/login` | Public | Establishes a Flask-Login session |
| `GET /api/auth/me` | Required | Returns current user and department |
| `GET /api/products` | Required | Lists active products |
| `GET /api/products/<id>` | Required | Returns active product detail by ID |
| `GET /api/categories` | Required | Lists categories |
| `POST /api/cart/items` | Required | Adds an item to the caller's cart |
| `PATCH /api/cart/items/<id>` | Required; item owner | Updates cart quantity |
| `DELETE /api/cart/items/<id>` | Required; item owner | Removes a cart item |
| `GET /api/orders` | Required; role scoped | Lists accessible purchase orders |
| `GET /api/orders/<id>` | Required; role scoped | Returns one accessible order |
| `POST /api/simulator/preview` | Required | Validates positive integer paise and evaluates budget before approval tiers |
| `GET /api/analytics` | Required | Returns aggregate counts and expenditure |

There is no `POST /api/orders` route, no API approval route, and no API budget
route in the inspected route modules. Checkout and approval are HTML form flows.
API test cases must use the routes that exist and must not represent these
missing routes as implemented.

## Data model and business behavior

The database defines roles, departments and budgets; users; categories and
products; carts and cart items; policies; purchase orders and immutable order
items; approval records and status history; inventory and budget reservations;
risk assessments; notifications; and audit logs.

The order service computes totals in integer paise, validates positive
purchase amounts, checks the current available budget before rule thresholds,
and repeats the budget check before writes in the transaction. It records a
policy version, detects duplicate/split purchases, calculates a risk score, and
then either automatically approves the request or reserves budget and stock
for review. Approval and cancellation routes update reservations and write
history, audit and notification records. SQLite does not implement row-level
`FOR UPDATE`; the isolated tests verify transaction-time re-evaluation but do
not claim multi-process concurrency guarantees.

## Corrected findings and remaining test cautions

The pre-fix failures and their captured output are retained under
`qa/reports/before-fix/`. Regression coverage now verifies these corrections:

1. BR-04 budget shortfall blocks before policy/risk thresholds, reports exact
   integer-paise shortfall, and is rechecked before a purchase is persisted.
2. The simulator and order service reject zero/negative amounts; the simulator
   also rejects missing, non-integer and malformed paise values.
3. Decimal rupees are parsed without floating-point arithmetic and stored as
   integer paise. Currency rendering uses the shared Indian grouping formatter.
4. Inactive products are excluded from both catalogue API lookups.
5. Approvals are restricted to valid pending states and the proper reviewer;
   senior-stage decisions require an eligible Administrator.
6. Approval routing reads the active policy threshold, and rejection records
   the correct approval stage.
7. Demo login honors its feature flag.
8. Policy simulation replays historical orders without changing active policy,
   purchase or history records.
9. QA dashboard metrics are read from actual JUnit, coverage, workbook, defect
   and screenshot artifacts; access is explicitly opt-in and local-only.

Duplicate and split detection still follows the service's configured windows
and status filters. Browser selectors are mixed; tests prefer stable IDs,
`data-testid` and accessible names.

## Existing test assets and coverage boundaries

- The project now has unit, API, database, business-rule, integration and
  Selenium test modules under `tests/`, using isolated temporary SQLite files.
- `run_tests.py` emits JUnit XML, HTML, and coverage JSON/HTML. Selenium failure
  images and sanitized sidecars are stored under `qa/screenshots/`.
- `scripts/update_catalogue_seed.py` updates only recognized seeded catalogue
  fields; it does not rewrite historical `PurchaseOrderItem` price snapshots.
- Test suites never use `instance/ordercheck.db`; the explicit catalogue update
  is the only requested operation that changes its known seeded product rows.

## Testing availability classification

| Feature | Classification | Reason |
|---|---|---|
| Login, catalogue, cart, checkout, approvals, budget, analytics, simulator | Implemented and testable | Local routes and SQLAlchemy models exist |
| Role access and department scoping | Implemented and testable | Flask-Login and route filters exist |
| Product comparison, wishlist user workflow | Missing/partial | Wishlist persistence model exists; no wishlist route or UI workflow found |
| Purchase creation and approval through JSON API | Missing | No order-create or approval API route found |
| External CDW integration | Out of scope / blocked | No local integration implementation found; tests must not call public CDW systems |
| Concurrent oversell behavior | Partially testable | Reservations exist, but no concurrency/locking strategy is evident in the reviewed service |
| Time-window behavior | Testable with controlled service clock | Split/duplicate checks read `utcnow`; tests can freeze the service clock with monkeypatch |
