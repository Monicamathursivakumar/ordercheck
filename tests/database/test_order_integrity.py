import re
from sqlalchemy import text

import pytest

from app import db, format_inr
from app.models.core import (
    ApprovalRecord,
    AuditLog,
    BudgetReservation,
    InventoryReservation,
    OrderStatusHistory,
    PurchaseOrder,
    PurchaseOrderItem,
)
from app.services.order_service import create_order


def _login(client, user, password):
    response = client.post(
        "/api/auth/login",
        json={"email": user.email, "password": password},
    )
    assert response.status_code == 200


def _csrf_token(client, path):
    page = client.get(path)
    assert page.status_code == 200, page.get_data(as_text=True)
    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        page.get_data(as_text=True),
    )
    assert match, page.get_data(as_text=True)
    return match.group(1)


def _place_order(data, *, quantity=1, key="db-integrity-default"):
    product = data["products"]["standard"]
    return create_order(
        data["users"]["employee"],
        [{"product": product, "quantity": quantity}],
        "Persist a database integrity test purchase.",
        idempotency_key=key,
    )


@pytest.mark.database
def test_order_and_order_item_are_persisted_with_exact_paise_total(
    app_context, seeded
):
    order, _, status = _place_order(seeded, quantity=3)

    stored = db.session.get(PurchaseOrder, order.id)
    item = PurchaseOrderItem.query.filter_by(order_id=order.id).one()
    assert status == 201
    assert stored.total_paise == item.line_total_paise
    assert item.line_total_paise == item.unit_price_paise * item.quantity


@pytest.mark.database
def test_auto_approved_purchase_deducts_stock_exactly_once(app_context, seeded):
    product = seeded["products"]["standard"]
    stock_before = product.physical_stock
    order, _, status = _place_order(seeded, quantity=2)

    db.session.refresh(product)
    assert status == 201
    assert order.status == "Automatically Approved"
    assert product.physical_stock == stock_before - 2
    assert product.reserved_stock == 0


@pytest.mark.database
def test_pending_order_reserves_stock_and_budget_without_approving_spend(
    app_context, seeded
):
    product = seeded["products"]["standard"]
    product.unit_price_paise = 5_000_100
    budget = seeded["departments"]["IT"].budget
    order, _, status = _place_order(seeded, quantity=1)

    db.session.refresh(product)
    db.session.refresh(budget)
    assert status == 201
    assert order.status == "Pending Manager"
    assert product.reserved_stock == 1
    assert budget.reserved_paise == order.total_paise
    assert budget.approved_paise == 0
    assert InventoryReservation.query.filter_by(order_id=order.id).count() == 1
    assert BudgetReservation.query.filter_by(order_id=order.id).count() == 1


@pytest.mark.database
def test_purchase_records_policy_version_at_submission(app_context, seeded):
    order, _, status = _place_order(seeded)

    assert status == 201
    assert order.policy_version == seeded["policy"].version


@pytest.mark.database
def test_submission_creates_audit_and_status_history(app_context, seeded):
    order, _, status = _place_order(seeded)

    assert status == 201
    assert AuditLog.query.filter_by(
        action="PURCHASE_SUBMITTED",
        entity_type="purchase_order",
        entity_id=str(order.id),
    ).count() == 1
    assert OrderStatusHistory.query.filter_by(
        order_id=order.id, status=order.status
    ).count() == 1


@pytest.mark.database
def test_insufficient_budget_rejection_does_not_write_order_or_reservations(
    app_context, seeded
):
    product = seeded["products"]["standard"]
    budget = seeded["departments"]["IT"].budget
    budget.allocated_paise = product.unit_price_paise - 1
    orders_before = PurchaseOrder.query.count()
    stock_before = product.physical_stock

    order, message, status = _place_order(seeded)

    assert order is None
    assert message == "Purchase exceeds the available department budget by ₹0.01."
    assert status == 422
    assert PurchaseOrder.query.count() == orders_before
    assert product.physical_stock == stock_before
    assert budget.reserved_paise == 0
    assert InventoryReservation.query.count() == 0
    assert BudgetReservation.query.count() == 0


@pytest.mark.database
def test_budget_shortfall_is_reported_exactly_and_purchase_is_not_written(
    app_context, seeded
):
    product = seeded["products"]["standard"]
    budget = seeded["departments"]["IT"].budget
    budget.allocated_paise = product.unit_price_paise - 1
    before_orders = PurchaseOrder.query.count()

    order, message, status = _place_order(
        seeded, key="budget-shortfall-one-paise"
    )

    assert order is None
    assert status == 422
    assert message == "Purchase exceeds the available department budget by ₹0.01."
    assert PurchaseOrder.query.count() == before_orders
    assert InventoryReservation.query.count() == 0
    assert BudgetReservation.query.count() == 0


@pytest.mark.database
def test_purchase_exactly_equal_to_available_budget_is_allowed(app_context, seeded):
    product = seeded["products"]["standard"]
    budget = seeded["departments"]["IT"].budget
    budget.allocated_paise = product.unit_price_paise
    budget.approved_paise = 0
    budget.reserved_paise = 0

    order, _, status = _place_order(seeded, key="budget-exact-match")

    assert status == 201
    assert order.total_paise == product.unit_price_paise


@pytest.mark.database
@pytest.mark.parametrize(
    ("amount_paise", "expected_status", "shortfall_paise"),
    [
        (358_056_999, 201, 0),
        (358_057_000, 201, 0),
        (358_057_001, 422, 1),
        (358_057_100, 422, 100),
    ],
)
def test_actual_purchase_enforces_department_budget_at_paise_boundaries(
    app_context, seeded, amount_paise, expected_status, shortfall_paise
):
    product = seeded["products"]["standard"]
    budget = seeded["departments"]["IT"].budget
    product.unit_price_paise = amount_paise
    budget.allocated_paise = 358_057_000
    budget.approved_paise = 0
    budget.reserved_paise = 0
    orders_before = PurchaseOrder.query.count()

    order, message, status = _place_order(
        seeded, key=f"actual-budget-boundary-{amount_paise}"
    )

    assert status == expected_status
    if shortfall_paise:
        assert order is None
        assert format_inr(shortfall_paise) in message
        assert PurchaseOrder.query.count() == orders_before
        assert BudgetReservation.query.count() == 0
        assert InventoryReservation.query.count() == 0
    else:
        assert order.total_paise == amount_paise


@pytest.mark.database
def test_order_rechecks_budget_after_policy_analysis(
    app_context, seeded, monkeypatch
):
    import app.services.order_service as order_service

    product = seeded["products"]["standard"]
    budget = seeded["departments"]["IT"].budget
    budget.allocated_paise = product.unit_price_paise + 100
    original_detect_duplicate = order_service.detect_duplicate

    def consume_budget_before_final_check(*args, **kwargs):
        budget.reserved_paise = 101
        db.session.flush()
        return original_detect_duplicate(*args, **kwargs)

    monkeypatch.setattr(
        order_service, "detect_duplicate", consume_budget_before_final_check
    )
    before_orders = PurchaseOrder.query.count()

    order, message, status = _place_order(
        seeded, key="budget-transaction-recheck"
    )

    assert order is None
    assert status == 422
    assert message == "Purchase exceeds the available department budget by ₹0.01."
    assert PurchaseOrder.query.count() == before_orders
    assert BudgetReservation.query.count() == 0
    assert InventoryReservation.query.count() == 0


@pytest.mark.database
def test_insufficient_stock_rejection_does_not_write_business_records(
    app_context, seeded
):
    product = seeded["products"]["standard"]
    product.physical_stock = 1
    orders_before = PurchaseOrder.query.count()

    order, message, status = _place_order(seeded, quantity=2)

    assert order is None
    assert "available" in message
    assert status == 422
    assert PurchaseOrder.query.count() == orders_before
    assert product.reserved_stock == 0
    assert InventoryReservation.query.count() == 0


@pytest.mark.database
def test_zero_quantity_rejection_does_not_write_business_records(app_context, seeded):
    orders_before = PurchaseOrder.query.count()

    order, message, status = _place_order(seeded, quantity=0)

    assert order is None
    assert "positive" in message
    assert status == 422
    assert PurchaseOrder.query.count() == orders_before


@pytest.mark.database
@pytest.mark.parametrize("price_paise", [0, -1])
def test_zero_or_negative_purchase_amount_is_rejected_without_writes(
    app_context, seeded, price_paise
):
    product = seeded["products"]["standard"]
    product.unit_price_paise = price_paise
    before_orders = PurchaseOrder.query.count()
    before_reservations = BudgetReservation.query.count()

    order, message, status = _place_order(
        seeded, key=f"invalid-total-{price_paise}"
    )

    assert order is None
    assert status == 422
    assert "price" in message.lower() or "greater than zero" in message.lower()
    assert PurchaseOrder.query.count() == before_orders
    assert BudgetReservation.query.count() == before_reservations


@pytest.mark.database
def test_order_item_price_is_a_historical_snapshot(app_context, seeded):
    product = seeded["products"]["standard"]
    original_price = product.unit_price_paise
    order, _, status = _place_order(seeded)
    product.unit_price_paise = original_price + 99_999
    db.session.commit()

    stored_item = PurchaseOrderItem.query.filter_by(order_id=order.id).one()
    assert status == 201
    assert product.unit_price_paise != stored_item.unit_price_paise
    assert stored_item.unit_price_paise == original_price
    assert stored_item.line_total_paise == original_price


@pytest.mark.database
def test_duplicate_idempotency_key_does_not_change_stock_or_budget(
    app_context, seeded
):
    product = seeded["products"]["standard"]
    budget = seeded["departments"]["IT"].budget
    first, _, first_status = _place_order(seeded, key="db-idempotent")
    stock_after_first = product.physical_stock
    approved_after_first = budget.approved_paise
    second, message, second_status = _place_order(seeded, key="db-idempotent")

    db.session.refresh(product)
    db.session.refresh(budget)
    assert first_status == 201
    assert second_status == 409
    assert message == "duplicate"
    assert second.id == first.id
    assert product.physical_stock == stock_after_first
    assert budget.approved_paise == approved_after_first
    assert PurchaseOrder.query.filter_by(idempotency_key="db-idempotent").count() == 1


@pytest.mark.database
def test_foreign_key_check_reports_no_invalid_rows(app_context, seeded):
    _place_order(seeded)
    violations = db.session.execute(text("PRAGMA foreign_key_check")).all()
    assert violations == []


@pytest.mark.database
def test_rejected_order_releases_reserved_budget_without_deducting_stock(
    app, app_context, client, seeded
):
    employee = seeded["users"]["employee"]
    manager = seeded["users"]["manager"]
    product = seeded["products"]["standard"]
    product.unit_price_paise = 5_000_100
    order, _, status = _place_order(seeded, quantity=2, key="reject-release-001")
    stock_before = product.physical_stock
    assert status == 201
    assert order.status == "Pending Manager"
    assert product.reserved_stock == 2

    requester = client
    assert requester.post(
        "/api/auth/login",
        json={"email": employee.email, "password": seeded["password"]},
    ).status_code == 200
    reviewer = app.test_client()
    assert reviewer.post(
        "/api/auth/login",
        json={"email": manager.email, "password": seeded["password"]},
    ).status_code == 200
    page = reviewer.get("/approvals")
    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        page.get_data(as_text=True),
    )
    assert match
    result = reviewer.post(
        f"/approvals/{order.id}/reject",
        data={"csrf_token": match.group(1), "reason": "No longer required."},
        follow_redirects=False,
    )
    db.session.refresh(product)
    db.session.refresh(employee.department.budget)

    assert result.status_code == 302
    assert order.status == "Rejected"
    assert product.reserved_stock == 0
    assert product.physical_stock == stock_before
    assert employee.department.budget.reserved_paise == 0
    assert BudgetReservation.query.filter_by(order_id=order.id, released=True).count() == 1
    assert ApprovalRecord.query.filter_by(
        order_id=order.id, action="reject"
    ).count() == 1


@pytest.mark.database
def test_repeated_cancel_attempt_does_not_release_reservations_twice(
    app_context, client, seeded
):
    employee = seeded["users"]["employee"]
    product = seeded["products"]["standard"]
    product.unit_price_paise = 5_000_100
    order, _, status = _place_order(seeded, key="cancel-once-001")
    assert status == 201
    _login(client, employee, seeded["password"])

    token = _csrf_token(client, f"/orders/{order.id}")
    first = client.post(
        f"/orders/{order.id}/cancel",
        data={"csrf_token": token, "reason": "Requester withdrew request."},
        follow_redirects=False,
    )
    assert first.status_code == 302
    second = client.post(
        f"/orders/{order.id}/cancel",
        data={"csrf_token": token, "reason": "Repeated cancellation attempt."},
        follow_redirects=False,
    )

    db.session.refresh(product)
    assert second.status_code == 302
    assert order.status == "Cancelled"
    assert product.reserved_stock == 0
    assert InventoryReservation.query.filter_by(order_id=order.id, released=True).count() == 1
    assert OrderStatusHistory.query.filter_by(
        order_id=order.id, status="Cancelled"
    ).count() == 1


@pytest.mark.database
def test_available_stock_never_becomes_negative_after_valid_submission(
    app_context, seeded
):
    product = seeded["products"]["standard"]
    product.physical_stock = 3

    order, _, status = _place_order(seeded, quantity=3)

    db.session.refresh(product)
    assert status == 201
    assert order.status == "Automatically Approved"
    assert product.physical_stock == 0
    assert product.available_stock == 0
