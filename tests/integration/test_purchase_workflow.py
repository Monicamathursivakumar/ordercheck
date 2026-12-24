import re
from urllib.parse import urlparse

import pytest

from app import db
from app.models.core import (
    ApprovalRecord,
    AuditLog,
    BudgetReservation,
    Cart,
    CartItem,
    InventoryReservation,
    OrderStatusHistory,
    PurchaseOrder,
)
from tests.fixtures.orders import create_order


def _login(client, user):
    response = client.post(
        "/api/auth/login",
        json={"email": user.email, "password": "OrderCheck-Test-Password!"},
    )
    assert response.status_code == 200


def _csrf_token(client, path):
    response = client.get(path)
    assert response.status_code == 200
    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        response.get_data(as_text=True),
    )
    assert match, f"CSRF token not rendered on {path}"
    return match.group(1)


def _submit_cart(client, product, quantity, *, justification, idempotency_key):
    added = client.post(
        "/api/cart/items",
        json={"product_id": product.id, "quantity": quantity},
    )
    assert added.status_code == 200
    token = _csrf_token(client, "/cart")
    return client.post(
        "/cart/checkout",
        data={
            "csrf_token": token,
            "justification": justification,
            "idempotency_key": idempotency_key,
        },
        follow_redirects=False,
    )


@pytest.mark.integration
@pytest.mark.database
def test_employee_checkout_persists_auto_approved_order_and_accounting(
    app, app_context, client, seeded, database_session
):
    employee = seeded["users"]["employee"]
    product = seeded["products"]["standard"]
    starting_stock = product.physical_stock
    starting_budget = employee.department.budget.approved_paise
    _login(client, employee)

    response = _submit_cart(
        client,
        product,
        2,
        justification="Replace damaged meeting room monitors.",
        idempotency_key="workflow-auto-001",
    )

    order_id = int(urlparse(response.headers["Location"]).path.rsplit("/", 1)[1])
    order = db.session.get(PurchaseOrder, order_id)
    database_session.refresh(product)
    database_session.refresh(employee.department.budget)
    cart = Cart.query.filter_by(user_id=employee.id).one()
    assert response.status_code == 302
    assert order.status == "Automatically Approved"
    assert order.total_paise == product.unit_price_paise * 2
    assert order.items[0].unit_price_paise == product.unit_price_paise
    assert order.items[0].line_total_paise == order.total_paise
    assert product.physical_stock == starting_stock - 2
    assert employee.department.budget.approved_paise == starting_budget + order.total_paise
    assert not cart.items
    assert AuditLog.query.filter_by(
        entity_type="purchase_order", entity_id=str(order.id)
    ).count() >= 1


@pytest.mark.integration
@pytest.mark.database
def test_manager_approval_converts_reservations_to_spend_once(
    app, app_context, client, seeded, database_session
):
    employee = seeded["users"]["employee"]
    manager = seeded["users"]["manager"]
    product = seeded["products"]["standard"]
    product.unit_price_paise = 5_000_100
    db.session.commit()
    stock_before = product.physical_stock
    budget = employee.department.budget
    _login(client, employee)
    submitted = _submit_cart(
        client,
        product,
        1,
        justification="Replace required shared testing equipment.",
        idempotency_key="workflow-manager-001",
    )
    order_id = int(urlparse(submitted.headers["Location"]).path.rsplit("/", 1)[1])
    assert db.session.get(PurchaseOrder, order_id).status == "Pending Manager"
    assert product.physical_stock == stock_before
    assert product.reserved_stock == 1
    assert budget.reserved_paise == 5_000_100

    client.get("/logout")
    _login(client, manager)
    token = _csrf_token(client, "/approvals")
    decision = client.post(
        f"/approvals/{order_id}/approve",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    order = db.session.get(PurchaseOrder, order_id)
    database_session.refresh(product)
    database_session.refresh(budget)

    assert decision.status_code == 302
    assert order.status == "Approved"
    assert order.manager_id == manager.id
    assert product.reserved_stock == 0
    assert product.physical_stock == stock_before - 1
    assert budget.reserved_paise == 0
    assert budget.approved_paise == 5_000_100
    assert ApprovalRecord.query.filter_by(order_id=order_id).count() == 1
    assert OrderStatusHistory.query.filter_by(order_id=order_id).count() == 2


@pytest.mark.integration
def test_rejected_checkout_form_does_not_create_order_or_clear_cart(
    app_context, client, seeded
):
    employee = seeded["users"]["employee"]
    _login(client, employee)
    added = client.post(
        "/api/cart/items",
        json={"product_id": seeded["products"]["standard"].id, "quantity": 1},
    )
    assert added.status_code == 200
    orders_before = PurchaseOrder.query.count()
    token = _csrf_token(client, "/cart")
    response = client.post(
        "/cart/checkout",
        data={"csrf_token": token, "justification": "short"},
        follow_redirects=False,
    )

    cart = Cart.query.filter_by(user_id=employee.id).one()
    assert response.status_code == 302
    assert PurchaseOrder.query.count() == orders_before
    assert len(cart.items) == 1


@pytest.mark.integration
def test_idempotency_key_prevents_duplicate_purchase_write(
    app_context, seeded, database_session
):
    from app.services.order_service import create_order

    employee = seeded["users"]["employee"]
    product = seeded["products"]["standard"]
    key = "idempotency-repeat-001"
    first, _, first_status = create_order(
        employee,
        [{"product": product, "quantity": 1}],
        "Create the original idempotent request.",
        idempotency_key=key,
    )
    stock_after_first = product.physical_stock
    budget_after_first = employee.department.budget.approved_paise
    second, message, second_status = create_order(
        employee,
        [{"product": product, "quantity": 1}],
        "Retry the same idempotent request.",
        idempotency_key=key,
    )
    database_session.refresh(product)

    assert first_status == 201
    assert second_status == 409
    assert second.id == first.id
    assert message == "duplicate"
    assert product.physical_stock == stock_after_first
    assert employee.department.budget.approved_paise == budget_after_first
    assert PurchaseOrder.query.filter_by(idempotency_key=key).count() == 1


@pytest.mark.integration
@pytest.mark.database
def test_cancelled_pending_purchase_releases_inventory_and_budget_once(
    app_context, client, seeded, database_session
):
    employee = seeded["users"]["employee"]
    product = seeded["products"]["standard"]
    product.unit_price_paise = 5_000_100
    order, decision, status = __import__(
        "app.services.order_service", fromlist=["create_order"]
    ).create_order(
        employee,
        [{"product": product, "quantity": 2}],
        "Reserve shared devices before requester cancellation.",
        idempotency_key="cancel-reservation-001",
    )
    assert status == 201, decision
    assert order.status == "Pending Manager"
    _login(client, employee)
    token = _csrf_token(client, f"/orders/{order.id}")

    response = client.post(
        f"/orders/{order.id}/cancel",
        data={"csrf_token": token, "reason": "Project need changed."},
        follow_redirects=False,
    )
    database_session.refresh(product)
    database_session.refresh(employee.department.budget)

    assert response.status_code == 302
    assert order.status == "Cancelled"
    assert product.reserved_stock == 0
    assert product.physical_stock == 20
    assert employee.department.budget.reserved_paise == 0
    assert InventoryReservation.query.filter_by(order_id=order.id, released=True).count() == 1
    assert BudgetReservation.query.filter_by(order_id=order.id, released=True).count() == 1
    assert OrderStatusHistory.query.filter_by(order_id=order.id, status="Cancelled").count() == 1
