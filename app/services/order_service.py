from uuid import uuid4
from app import db, utcnow
from app.models.core import (
    AuditLog, BudgetReservation, DepartmentBudget, InventoryReservation, Notification,
    OrderStatusHistory, PurchaseOrder, PurchaseOrderItem, RiskAssessment
)
from app.services.approval_service import active_policy, evaluate, detect_duplicate, detect_split


def add_audit(user, action, entity_type, entity_id, previous=None, new=None, reason=None):
    db.session.add(AuditLog(
        user_id=user.id if user else None,
        role_name=user.role_name if user else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        previous_value=previous,
        new_value=new,
        reason=reason
    ))


def notify(user_id, title, message, link=None):
    db.session.add(Notification(user_id=user_id, title=title, message=message, link=link))


def create_order(user, items, justification, idempotency_key=None):
    idempotency_key = idempotency_key or str(uuid4())
    existing = PurchaseOrder.query.filter_by(idempotency_key=idempotency_key).first()
    if existing:
        return existing, "duplicate", 409

    if not items:
        return None, "Purchase must contain at least one item.", 422
    for item in items:
        product = item["product"]
        quantity = item["quantity"]
        if type(quantity) is not int or quantity <= 0:
            return None, "Quantity must be a positive whole number", 422
        if type(product.unit_price_paise) is not int or product.unit_price_paise < 0:
            return None, "Product price must be a non-negative whole-paise amount", 422
        if not product.active:
            return None, f"{product.name} is unavailable", 422
        if quantity > product.available_stock:
            return None, f"Only {product.available_stock} units of {product.name} are available", 422

    policy = active_policy()
    total = sum(item["product"].unit_price_paise * item["quantity"] for item in items)
    budget = DepartmentBudget.query.filter_by(
        department_id=user.department_id
    ).with_for_update().one()
    initial_decision = evaluate(
        total,
        policy=policy,
        available_budget_paise=budget.available_paise,
    )
    if initial_decision["level"] == "blocked":
        return None, initial_decision["recommendation"], 422
    if total <= 0:
        return None, "Purchase amount must be greater than zero.", 422
    available_budget = budget.available_paise

    product_ids = [item["product"].id for item in items]
    duplicate, previous = detect_duplicate(user.id, user.department_id, product_ids, policy)
    split, split_refs = detect_split(user.id, user.department_id, total, policy)
    risk_score = 15 if total > 10000000 else 0
    risk_score += 25 if duplicate else 0
    risk_score += 35 if split else 0
    if available_budget - total < user.department.budget.allocated_paise * 0.1:
        risk_score += 10
    risk_score = min(100, risk_score)
    budget = DepartmentBudget.query.filter_by(
        department_id=user.department_id
    ).with_for_update().populate_existing().one()
    decision = evaluate(
        total,
        duplicate,
        split,
        risk_score,
        policy,
        available_budget_paise=budget.available_paise,
    )
    if decision["level"] == "blocked":
        return None, decision["recommendation"], 422
    available_budget = budget.available_paise

    order = PurchaseOrder(
        order_number=f"OC-{utcnow().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}",
        requester_id=user.id,
        department_id=user.department_id,
        status="Automatically Approved" if decision["level"] == "automatic" else "Pending Manager",
        total_paise=total,
        justification=justification,
        policy_version=decision["policy_version"],
        idempotency_key=idempotency_key,
        risk_score=risk_score
    )
    db.session.add(order)
    db.session.flush()

    for item in items:
        product = item["product"]
        quantity = item["quantity"]
        db.session.add(PurchaseOrderItem(
            order_id=order.id, product_id=product.id, quantity=quantity,
            unit_price_paise=product.unit_price_paise,
            line_total_paise=product.unit_price_paise * quantity
        ))
        if order.status != "Automatically Approved":
            product.reserved_stock += quantity
            db.session.add(InventoryReservation(order_id=order.id, product_id=product.id, quantity=quantity))

    if order.status == "Automatically Approved":
        budget.approved_paise += total
        for item in items:
            item["product"].physical_stock -= item["quantity"]
    else:
        budget.reserved_paise += total
        db.session.add(BudgetReservation(order_id=order.id, department_id=user.department_id, amount_paise=total))

    factors = []
    if duplicate:
        factors.append({"name": "Potential duplicate purchase", "points": 25})
    if split:
        factors.append({"name": "Potential split purchase", "points": 35})
    if total > 10000000:
        factors.append({"name": "High-value purchase", "points": 15})
    if available_budget - total < budget.allocated_paise * 0.1:
        factors.append({"name": "Near-exhausted department budget", "points": 10})
    category = "Low" if risk_score < 30 else "Medium" if risk_score < 60 else "High" if risk_score < 80 else "Critical"
    db.session.add(RiskAssessment(order_id=order.id, score=risk_score, category=category, factors_json=str(factors)))

    db.session.add(OrderStatusHistory(order_id=order.id, status=order.status, actor_id=user.id,
                                     comment="Purchase submitted and evaluated."))
    add_audit(user, "PURCHASE_SUBMITTED", "purchase_order", order.id,
              new=f"status={order.status};total_paise={total};policy_version={order.policy_version}",
              reason=justification)
    notify(user.id, "Purchase submitted", f"{order.order_number} is {order.status.lower()}.",
           f"/orders/{order.id}")
    if split:
        add_audit(user, "POTENTIAL_SPLIT_PURCHASE", "purchase_order", order.id,
                  new=";".join(split_refs), reason="Cumulative 24-hour purchase value exceeded the automatic threshold.")
    if duplicate:
        add_audit(user, "POTENTIAL_DUPLICATE_PURCHASE", "purchase_order", order.id,
                  new=",".join(o.order_number for o in previous), reason="Similar products were found in the duplicate-review window.")
    db.session.commit()
    return order, decision, 201
