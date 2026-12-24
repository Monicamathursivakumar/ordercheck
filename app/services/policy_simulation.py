from dataclasses import dataclass

from app.models.core import AuditLog
from app.services.approval_service import evaluate


@dataclass(frozen=True)
class PolicySnapshot:
    version: int
    auto_limit_paise: int
    senior_limit_paise: int
    split_window_hours: int
    duplicate_window_hours: int
    high_risk_threshold: int


def policy_snapshot(policy):
    if policy:
        return PolicySnapshot(
            version=policy.version,
            auto_limit_paise=policy.auto_limit_paise,
            senior_limit_paise=policy.senior_limit_paise,
            split_window_hours=policy.split_window_hours,
            duplicate_window_hours=policy.duplicate_window_hours,
            high_risk_threshold=policy.high_risk_threshold,
        )
    return PolicySnapshot(1, 5_000_000, 10_000_000, 24, 168, 60)


def simulate_policy_impact(current, proposed, orders):
    order_ids = [str(order.id) for order in orders]
    audit_rows = AuditLog.query.filter(
        AuditLog.entity_type == "purchase_order",
        AuditLog.entity_id.in_(order_ids) if order_ids else AuditLog.id < 0,
        AuditLog.action.in_(
            ("POTENTIAL_DUPLICATE_PURCHASE", "POTENTIAL_SPLIT_PURCHASE")
        ),
    ).all()
    duplicate_orders = {
        row.entity_id for row in audit_rows
        if row.action == "POTENTIAL_DUPLICATE_PURCHASE"
    }
    split_orders = {
        row.entity_id for row in audit_rows
        if row.action == "POTENTIAL_SPLIT_PURCHASE"
    }
    before_counts = {"automatic": 0, "manager": 0, "senior": 0}
    after_counts = {"automatic": 0, "manager": 0, "senior": 0}
    changed_orders = 0

    for order in orders:
        duplicate = str(order.id) in duplicate_orders
        split = str(order.id) in split_orders
        before = evaluate(
            order.total_paise, duplicate, split, order.risk_score, current
        )["level"]
        after = evaluate(
            order.total_paise, duplicate, split, order.risk_score, proposed
        )["level"]
        before_counts[before] += 1
        after_counts[after] += 1
        changed_orders += before != after

    before_manager_reviews = before_counts["manager"] + before_counts["senior"]
    after_manager_reviews = after_counts["manager"] + after_counts["senior"]
    before_approval_steps = before_manager_reviews + before_counts["senior"]
    after_approval_steps = after_manager_reviews + after_counts["senior"]
    return {
        "orders_evaluated": len(orders),
        "changed_orders": changed_orders,
        "before_counts": before_counts,
        "after_counts": after_counts,
        "additional_approvals": max(0, after_approval_steps - before_approval_steps),
        "manager_reviews_before": before_manager_reviews,
        "manager_reviews_after": after_manager_reviews,
        "estimated_manager_minutes": after_manager_reviews * 15,
        "additional_manager_minutes": (
            after_manager_reviews - before_manager_reviews
        ) * 15,
        "manager_minutes_per_review": 15,
    }
