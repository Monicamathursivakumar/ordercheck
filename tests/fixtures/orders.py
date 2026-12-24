from uuid import uuid4

from app import db, utcnow
from app.models.core import (
    BudgetReservation,
    InventoryReservation,
    OrderStatusHistory,
    PurchaseOrder,
    PurchaseOrderItem,
)


def create_order(data, *, requester="employee", status="Pending Manager",
                 total_paise=1_000_000, items=None, manager_id=None,
                 created_at=None):
    user = data["users"][requester]
    order = PurchaseOrder(
        order_number=f"QA-{uuid4().hex[:12].upper()}",
        requester_id=user.id,
        department_id=user.department_id,
        status=status,
        total_paise=total_paise,
        justification="Automated test purchase for approved QA coverage.",
        policy_version=data["policy"].version,
        idempotency_key=f"qa-{uuid4()}",
        manager_id=manager_id,
        created_at=created_at or utcnow(),
    )
    db.session.add(order)
    db.session.flush()
    for product_key, quantity in items or []:
        product = data["products"][product_key]
        db.session.add(PurchaseOrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=quantity,
            unit_price_paise=product.unit_price_paise,
            line_total_paise=product.unit_price_paise * quantity,
        ))
    db.session.add(OrderStatusHistory(
        order_id=order.id,
        status=status,
        actor_id=user.id,
        comment="Automated QA fixture.",
    ))
    return order


def add_pending_reservations(order, product, quantity):
    product.reserved_stock += quantity
    order.department.budget.reserved_paise += order.total_paise
    db.session.add(InventoryReservation(
        order_id=order.id,
        product_id=product.id,
        quantity=quantity,
    ))
    db.session.add(BudgetReservation(
        order_id=order.id,
        department_id=order.department_id,
        amount_paise=order.total_paise,
    ))
