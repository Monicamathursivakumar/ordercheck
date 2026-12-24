import re

import pytest

from app import db
from app.models.core import ApprovalRecord, PurchaseOrder
from app.services.order_service import create_order
from tests.fixtures.orders import create_order as create_order_fixture


def _login(client, user, password):
    response = client.post(
        "/api/auth/login",
        json={"email": user.email, "password": password},
    )
    assert response.status_code == 200


def _csrf_token(client, path):
    page = client.get(path)
    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        page.get_data(as_text=True),
    )
    if not match:
        page = client.get("/insights")
        match = re.search(
            r'name="csrf_token"\s+value="([^"]+)"',
            page.get_data(as_text=True),
        )
    assert match
    return match.group(1)


@pytest.mark.business_rules
def test_requester_manager_cannot_approve_own_purchase(
    app, app_context, seeded
):
    manager = seeded["users"]["manager"]
    product = seeded["products"]["standard"]
    product.unit_price_paise = 5_000_100
    order, _, status = create_order(
        manager,
        [{"product": product, "quantity": 1}],
        "Manager requests equipment for their own department.",
        idempotency_key="self-approval-001",
    )
    assert status == 201
    create_order_fixture(
        seeded, requester="employee_peer", total_paise=5_000_100
    )
    reviewer = app.test_client()
    _login(reviewer, manager, seeded["password"])
    token = _csrf_token(reviewer, "/approvals")

    response = reviewer.post(
        f"/approvals/{order.id}/approve",
        data={"csrf_token": token},
        follow_redirects=False,
    )

    assert response.status_code == 302, response.get_data(as_text=True)
    assert order.status == "Pending Manager"
    assert ApprovalRecord.query.filter_by(order_id=order.id).count() == 0


@pytest.mark.business_rules
def test_senior_purchase_requires_distinct_manager_then_administrator(
    app, app_context, seeded
):
    employee = seeded["users"]["employee"]
    manager = seeded["users"]["manager"]
    administrator = seeded["users"]["administrator"]
    product = seeded["products"]["standard"]
    product.unit_price_paise = 10_000_100
    order, _, status = create_order(
        employee,
        [{"product": product, "quantity": 1}],
        "Request equipment requiring the senior approval stage.",
        idempotency_key="senior-approval-001",
    )
    assert status == 201
    manager_client = app.test_client()
    _login(manager_client, manager, seeded["password"])
    token = _csrf_token(manager_client, "/approvals")
    manager_client.post(
        f"/approvals/{order.id}/approve",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert order.status == "Pending Senior"
    assert order.manager_id == manager.id
    assert ApprovalRecord.query.filter_by(
        order_id=order.id, stage="Manager", action="approve"
    ).count() == 1

    token = _csrf_token(manager_client, "/approvals")
    manager_client.post(
        f"/approvals/{order.id}/approve",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert order.status == "Pending Senior"
    assert ApprovalRecord.query.filter_by(
        order_id=order.id, stage="Senior"
    ).count() == 0

    manager_client.get("/logout")
    _login(manager_client, administrator, seeded["password"])
    token = _csrf_token(manager_client, "/approvals")
    response = manager_client.post(
        f"/approvals/{order.id}/approve",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    db.session.refresh(order)

    assert response.status_code == 302, response.get_data(as_text=True)
    assert order.status == "Approved"
    assert order.senior_id == administrator.id
    assert ApprovalRecord.query.filter_by(
        order_id=order.id, stage="Senior", action="approve"
    ).count() == 1


@pytest.mark.business_rules
@pytest.mark.parametrize("action", ["approve", "reject"])
def test_manager_cannot_act_on_pending_senior_request(
    app, app_context, seeded, action
):
    manager = seeded["users"]["manager"]
    order = create_order_fixture(
        seeded,
        requester="employee",
        status="Pending Senior",
        total_paise=15_000_000,
        manager_id=manager.id,
    )
    reviewer = app.test_client()
    _login(reviewer, manager, seeded["password"])
    token = _csrf_token(reviewer, "/approvals")
    response = reviewer.post(
        f"/approvals/{order.id}/{action}",
        data={"csrf_token": token, "reason": "Not authorized for senior stage."},
        follow_redirects=False,
    )

    db.session.refresh(order)
    assert response.status_code == 302
    assert order.status == "Pending Senior"
    assert ApprovalRecord.query.filter_by(order_id=order.id).count() == 0


@pytest.mark.business_rules
def test_manager_ui_explains_disabled_pending_senior_actions(
    app, app_context, seeded
):
    manager = seeded["users"]["manager"]
    order = create_order_fixture(
        seeded,
        requester="employee",
        status="Pending Senior",
        total_paise=15_000_000,
        manager_id=manager.id,
    )
    reviewer = app.test_client()
    _login(reviewer, manager, seeded["password"])

    response = reviewer.get("/approvals")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert order.order_number in html
    assert "Senior approval requires an administrator." in html
    assert f'action="/approvals/{order.id}/approve"' not in html
    assert f'action="/approvals/{order.id}/reject"' not in html


@pytest.mark.business_rules
def test_rejection_requires_a_meaningful_reason(app, app_context, seeded):
    order = create_order_fixture(seeded, total_paise=5_000_100)
    reviewer = app.test_client()
    manager = seeded["users"]["manager"]
    _login(reviewer, manager, seeded["password"])
    token = _csrf_token(reviewer, "/approvals")

    reviewer.post(
        f"/approvals/{order.id}/reject",
        data={"csrf_token": token, "reason": "no"},
        follow_redirects=False,
    )

    assert order.status == "Pending Manager"
    assert ApprovalRecord.query.filter_by(order_id=order.id).count() == 0


@pytest.mark.business_rules
def test_only_pending_orders_can_be_reviewed(app, app_context, seeded):
    app.config["WTF_CSRF_ENABLED"] = False
    order = create_order_fixture(seeded, status="Submitted", total_paise=100_000)
    reviewer = app.test_client()
    manager = seeded["users"]["manager"]
    _login(reviewer, manager, seeded["password"])

    reviewer.post(
        f"/approvals/{order.id}/approve",
        data={},
        follow_redirects=False,
    )

    assert order.status == "Submitted"
    assert ApprovalRecord.query.filter_by(order_id=order.id).count() == 0


@pytest.mark.business_rules
def test_approval_route_uses_active_policy_senior_limit(
    app, app_context, seeded
):
    employee = seeded["users"]["employee"]
    manager = seeded["users"]["manager"]
    policy = seeded["policy"]
    policy.senior_limit_paise = 20_000_000
    product = seeded["products"]["standard"]
    product.unit_price_paise = 15_000_000
    order, _, status = create_order(
        employee,
        [{"product": product, "quantity": 1}],
        "Validate a non-default active policy senior threshold.",
        idempotency_key="custom-senior-limit-001",
    )
    assert status == 201
    assert order.status == "Pending Manager"
    reviewer = app.test_client()
    _login(reviewer, manager, seeded["password"])
    token = _csrf_token(reviewer, "/approvals")
    reviewer.post(
        f"/approvals/{order.id}/approve",
        data={"csrf_token": token},
        follow_redirects=False,
    )

    assert order.status == "Approved"
