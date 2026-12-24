from datetime import timedelta
from app import db, utcnow
from app.models.core import PurchaseOrder, PurchasePolicy
from app.money import format_inr


def active_policy():
    return PurchasePolicy.query.filter_by(active=True).order_by(PurchasePolicy.version.desc()).first()


def evaluate(total_paise, duplicate=False, split=False, risk_score=0, policy=None,
             available_budget_paise=None):
    policy = policy or active_policy()
    auto_limit = policy.auto_limit_paise if policy else 5000000
    senior_limit = policy.senior_limit_paise if policy else 10000000
    factors = []

    budget_shortfall = (
        max(0, total_paise - available_budget_paise)
        if available_budget_paise is not None else 0
    )
    if budget_shortfall:
        return {
            "level": "blocked",
            "recommendation": (
                "Purchase exceeds the available department budget by "
                f"{format_inr(budget_shortfall)}."
            ),
            "factors": [{
                "rule": "BR-04",
                "result": "blocked",
                "reason": (
                    f"Available budget is {format_inr(available_budget_paise)}; "
                    f"shortfall is {format_inr(budget_shortfall)}."
                ),
            }],
            "policy_version": policy.version if policy else 1,
            "budget_shortfall_paise": budget_shortfall,
            "available_budget_paise": available_budget_paise,
        }

    if total_paise > senior_limit:
        level = "senior"
        factors.append({"rule": "BR-03", "result": "escalated", "reason": f"Total exceeds {format_inr(senior_limit)} and requires manager then senior approval."})
    elif total_paise > auto_limit:
        level = "manager"
        factors.append({"rule": "BR-02", "result": "escalated", "reason": f"Total exceeds the {format_inr(auto_limit)} automatic approval limit."})
    else:
        level = "automatic"
        factors.append({"rule": "BR-01", "result": "passed", "reason": f"Total is within the {format_inr(auto_limit)} automatic approval limit."})

    if duplicate:
        level = "manager" if level == "automatic" else level
        factors.append({"rule": "DUP-01", "result": "escalated", "reason": "A similar purchase was detected and requires additional review."})
    if split:
        level = "manager" if level == "automatic" else level
        factors.append({"rule": "SPLIT-01", "result": "escalated", "reason": "Potential purchase splitting was detected in the configured rolling window."})
    if risk_score >= (policy.high_risk_threshold if policy else 60) and level == "automatic":
        level = "manager"
        factors.append({"rule": "RISK-01", "result": "escalated", "reason": "The rule-based risk indicator meets the high-risk review threshold."})

    if level == "senior":
        recommendation = "Send for manager review, then senior approval."
    elif level == "manager":
        recommendation = "Send to a manager for review."
    else:
        recommendation = "Eligible for automatic approval."
    return {
        "level": level,
        "recommendation": recommendation,
        "factors": factors,
        "policy_version": policy.version if policy else 1,
        "budget_shortfall_paise": 0,
        "available_budget_paise": available_budget_paise,
    }


def detect_split(user_id, department_id, amount_paise, policy=None):
    policy = policy or active_policy()
    hours = policy.split_window_hours if policy else 24
    cutoff = utcnow() - timedelta(hours=hours)
    orders = PurchaseOrder.query.filter(
        PurchaseOrder.requester_id == user_id,
        PurchaseOrder.department_id == department_id,
        PurchaseOrder.created_at >= cutoff,
        PurchaseOrder.status.in_(["Submitted", "Pending Manager", "Pending Senior", "Approved", "Automatically Approved"])
    ).all()
    total = sum(o.total_paise for o in orders)
    references = [o.order_number for o in orders]
    auto_limit = policy.auto_limit_paise if policy else 5000000
    potential_split = bool(orders) and total <= auto_limit and (total + amount_paise) > auto_limit
    return potential_split, references


def detect_duplicate(user_id, department_id, product_ids, policy=None):
    policy = policy or active_policy()
    hours = policy.duplicate_window_hours if policy else 168
    cutoff = utcnow() - timedelta(hours=hours)
    previous = []
    for order in PurchaseOrder.query.filter(
        PurchaseOrder.requester_id == user_id,
        PurchaseOrder.department_id == department_id,
        PurchaseOrder.created_at >= cutoff,
        PurchaseOrder.status.notin_(["Rejected", "Cancelled", "Expired"])
    ).all():
        ids = {item.product_id for item in order.items}
        if ids.intersection(set(product_ids)):
            previous.append(order)
    return len(previous) > 0, previous
