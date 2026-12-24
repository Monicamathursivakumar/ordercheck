# Architecture

OrderCheck follows a modular Flask application factory pattern:

- `app/models/core.py` — SQLAlchemy entities
- `app/routes/` — UI and REST route modules
- `app/services/` — approval, order and risk logic
- `app/templates/` — Jinja2 screens
- `app/static/` — CSS, JavaScript and local SVG illustrations
- `scripts/seed_data.py` — repeatable demonstration data

All monetary values are stored and calculated in integer paise. Database commits and reservation updates are executed transactionally.
