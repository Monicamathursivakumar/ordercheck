# OrderCheck implementation progress

## Completed

- Flask application foundation
- SQLAlchemy database models
- Authentication and role-aware navigation
- Six departments and repeatable sample data
- 30 sample products
- 60 historical purchase requests
- Catalogue, product detail, cart and checkout routes
- Purchase submission and basic approval/rejection workflows
- Inventory and budget reservations
- Risk, split and duplicate indicators
- Policy versioning and policy activation
- Dashboard, budget, analytics, audit and notifications screens
- Local purchase simulator and rule-based insights
- Baseline unittest smoke tests
- Browser verification of login, employee dashboard, catalogue, cart, checkout, order detail,
  manager approval, administrator approval, analytics, budget, policy, audit, simulator and insights
- Fixed cart projected-budget rendering and analytics JSON rendering
- Fixed the senior approval stage to require an initial manager stage
- Fixed API login to establish a Flask session
- Fixed split-purchase detection so it requires prior purchases in the rolling window

## Remaining / limited

- Wishlist-specific UI and product comparison UI can be added to the existing data/catalogue foundation.
- PDF/CSV report exports are represented in dashboard structure but need dedicated export endpoints.
- Historical policy sandbox replay is not persisted as a separate what-if result yet.
- Optional ML anomaly detection is intentionally omitted from the core baseline.
