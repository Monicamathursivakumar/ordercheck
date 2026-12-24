from app import db
from app.models.core import PurchasePolicy


def create_policy():
    policy = PurchasePolicy(
        version=1,
        auto_limit_paise=5_000_000,
        senior_limit_paise=10_000_000,
        split_window_hours=24,
        duplicate_window_hours=168,
        high_risk_threshold=60,
        active=True,
    )
    db.session.add(policy)
    db.session.flush()
    return policy
