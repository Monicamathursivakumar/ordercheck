import re

import pytest

from app import db
from app.models.core import (
    Category,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchasePolicy,
    Product,
)
from scripts.update_catalogue_seed import apply_catalogue_updates


def _login(client, user, password):
    response = client.post(
        "/api/auth/login",
        json={"email": user.email, "password": password},
    )
    assert response.status_code == 200


def _csrf_token(client, path):
    response = client.get(path)
    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        response.get_data(as_text=True),
    )
    assert match
    return match.group(1)


@pytest.mark.integration
def test_policy_simulation_compares_real_orders_without_activating_policy(
    app, app_context, seeded
):
    admin = seeded["users"]["administrator"]
    client = app.test_client()
    _login(client, admin, seeded["password"])
    policy = seeded["policy"]
    policy_version = policy.version
    policy_count = PurchasePolicy.query.count()
    order_count = PurchaseOrder.query.count()
    token = _csrf_token(client, "/admin/policies")

    response = client.post(
        "/admin/policies/simulate",
        data={
            "csrf_token": token,
            "auto_limit": "40000.00",
            "senior_limit": "80000.00",
            "split_window": "24",
            "duplicate_window": "168",
            "risk_threshold": "60",
        },
    )

    html = response.get_data(as_text=True)
    db.session.expire_all()
    assert response.status_code == 200
    assert "Policy simulation results" in html
    assert "CURRENT POLICY" in html
    assert "PROPOSED POLICY" in html
    assert "Historical purchase impact" in html
    assert "Additional approvals required" in html
    assert "Estimated manager workload" in html
    assert "Before and after" in html
    assert PurchasePolicy.query.count() == policy_count
    assert PurchaseOrder.query.count() == order_count
    assert db.session.get(PurchasePolicy, policy.id).active is True
    assert db.session.get(PurchasePolicy, policy.id).version == policy_version


@pytest.mark.integration
def test_catalogue_seed_update_keeps_historical_transaction_price(
    app_context, seeded
):
    category = Category(name="Business laptops")
    db.session.add(category)
    db.session.flush()
    product = Product(
        name="OrderCheck Business Lap OC-01",
        sku="OC-BUS-1000",
        brand="Nexa",
        category=category,
        description="Old seed description.",
        specifications="{}",
        unit_price_paise=350_000,
        physical_stock=4,
    )
    db.session.add(product)
    db.session.flush()
    historical_price = product.unit_price_paise
    order = PurchaseOrder(
        order_number="OC-CATALOGUE-HISTORY",
        requester_id=seeded["users"]["employee"].id,
        department_id=seeded["users"]["employee"].department_id,
        status="Approved",
        total_paise=historical_price,
        justification="Historical price snapshot verification.",
        policy_version=seeded["policy"].version,
        idempotency_key="catalogue-history-snapshot",
    )
    db.session.add(order)
    db.session.flush()
    item = PurchaseOrderItem(
        order_id=order.id,
        product_id=product.id,
        quantity=1,
        unit_price_paise=historical_price,
        line_total_paise=historical_price,
    )
    db.session.add(item)
    db.session.flush()

    assert apply_catalogue_updates([product]) == 1
    db.session.flush()

    assert product.name == "Nexa Business Laptop OC-01"
    assert product.unit_price_paise != historical_price
    assert item.unit_price_paise == historical_price
    assert item.line_total_paise == historical_price
    assert apply_catalogue_updates([seeded["products"]["standard"]]) == 0


@pytest.mark.integration
def test_qa_dashboard_is_admin_only_local_and_uses_report_evidence(
    app, app_context, seeded
):
    app.config["QA_DASHBOARD_ENABLED"] = True
    admin = seeded["users"]["administrator"]
    client = app.test_client()
    _login(client, admin, seeded["password"])

    response = client.get("/qa-dashboard")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    for label in (
        "Total tests",
        "Passed tests",
        "Failed tests",
        "Skipped tests",
        "Execution duration",
        "Requirement coverage",
        "Code coverage",
        "Defect reports",
        "Failure screenshots",
        "Regression history",
    ):
        assert label in html


@pytest.mark.integration
def test_qa_dashboard_rejects_external_host_even_for_admin(
    app, app_context, seeded
):
    app.config["QA_DASHBOARD_ENABLED"] = True
    admin = seeded["users"]["administrator"]
    client = app.test_client()
    _login(client, admin, seeded["password"])

    response = client.get(
        "/qa-dashboard",
        base_url="http://qa.example.test",
        follow_redirects=False,
    )

    assert response.status_code in (403, 404)


@pytest.mark.integration
def test_qa_dashboard_requires_administrator_role(app, app_context, seeded):
    app.config["QA_DASHBOARD_ENABLED"] = True
    client = app.test_client()
    _login(client, seeded["users"]["employee"], seeded["password"])

    response = client.get("/qa-dashboard", follow_redirects=False)

    assert response.status_code in (302, 403)
