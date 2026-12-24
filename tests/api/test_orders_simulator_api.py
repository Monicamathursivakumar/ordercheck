import pytest
import requests

from app import db, format_inr
from app.models.core import PurchaseOrder
from tests.fixtures.orders import create_order


@pytest.mark.api
def test_order_list_is_scoped_to_employee_requester(
    api_factory, base_url, seeded, database_session
):
    own_order = create_order(seeded, requester="employee")
    create_order(seeded, requester="employee_peer")
    database_session.commit()
    session, login = api_factory("employee")
    assert login.status_code == 200

    response = session.get(f"{base_url}/api/orders", timeout=5)

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [own_order.id]


@pytest.mark.api
def test_manager_order_list_is_scoped_to_department(
    api_factory, base_url, seeded, database_session
):
    local_order = create_order(seeded, requester="employee")
    create_order(seeded, requester="outsider")
    database_session.commit()
    session, login = api_factory("manager")
    assert login.status_code == 200

    response = session.get(f"{base_url}/api/orders", timeout=5)

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [local_order.id]


@pytest.mark.api
def test_order_detail_returns_persisted_status_and_policy(
    authenticated_api, base_url, seeded, database_session
):
    order = create_order(seeded, total_paise=1_234_500)
    database_session.commit()

    response = authenticated_api.get(
        f"{base_url}/api/orders/{order.id}", timeout=5
    )

    assert response.status_code == 200
    assert response.json()["total_paise"] == 1_234_500
    assert response.json()["policy_version"] == seeded["policy"].version


@pytest.mark.api
def test_employee_cannot_read_another_users_order(
    api_factory, base_url, seeded, database_session
):
    order = create_order(seeded, requester="employee_peer")
    database_session.commit()
    session, login = api_factory("employee")
    assert login.status_code == 200

    response = session.get(f"{base_url}/api/orders/{order.id}", timeout=5)

    assert response.status_code == 403
    assert response.json()["error"] == "Permission denied"


@pytest.mark.api
def test_unknown_order_id_returns_not_found(authenticated_api, base_url):
    response = authenticated_api.get(f"{base_url}/api/orders/999999", timeout=5)

    assert response.status_code == 404
    assert response.json()["error"] == "Order not found"


@pytest.mark.api
def test_simulator_returns_decision_without_persisting_business_changes(
    authenticated_api, base_url, seeded, database_session
):
    initial_orders = PurchaseOrder.query.count()
    product = seeded["products"]["standard"]
    stock_before = product.physical_stock
    budget = seeded["departments"]["IT"].budget
    approved_before = budget.approved_paise
    reserved_before = budget.reserved_paise

    response = authenticated_api.post(
        f"{base_url}/api/simulator/preview",
        json={"amount_paise": 5_000_100},
        timeout=5,
    )

    database_session.refresh(product)
    database_session.refresh(budget)
    assert response.status_code == 200
    assert response.json()["mode"] == "Simulation"
    assert response.json()["level"] == "manager"
    assert PurchaseOrder.query.count() == initial_orders
    assert product.physical_stock == stock_before
    assert budget.approved_paise == approved_before
    assert budget.reserved_paise == reserved_before


@pytest.mark.api
@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"amount_paise": -1}, "negative"),
        ({"amount_paise": "not-an-integer"}, "integer"),
    ],
)
def test_simulator_rejects_invalid_amounts(
    authenticated_api, base_url, payload, message
):
    response = authenticated_api.post(
        f"{base_url}/api/simulator/preview", json=payload, timeout=5
    )

    assert response.status_code == 422
    assert message in response.json()["error"].lower()


@pytest.mark.api
def test_simulator_rejects_fractional_paise_amount(authenticated_api, base_url):
    response = authenticated_api.post(
        f"{base_url}/api/simulator/preview",
        json={"amount_paise": 123.75},
        timeout=5,
    )
    assert response.status_code == 422


@pytest.mark.api
@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"amount_paise": 0},
        {"amount_paise": ""},
    ],
)
def test_simulator_rejects_missing_empty_zero_and_fractional_amounts(
    authenticated_api, base_url, payload
):
    response = authenticated_api.post(
        f"{base_url}/api/simulator/preview", json=payload, timeout=5
    )
    assert response.status_code == 422


@pytest.mark.api
@pytest.mark.parametrize(
    ("amount_paise", "risk_score", "expected_level", "expected_shortfall"),
    [
        (358_056_999, 0, "senior", 0),
        (358_057_000, 0, "senior", 0),
        (358_057_100, 0, "blocked", 100),
        (358_057_001, 0, "blocked", 1),
        (358_057_001, 100, "blocked", 1),
    ],
)
def test_simulator_enforces_available_budget_before_policy_levels(
    authenticated_api,
    base_url,
    seeded,
    amount_paise,
    risk_score,
    expected_level,
    expected_shortfall,
):
    budget = seeded["departments"]["IT"].budget
    budget.allocated_paise = 358_057_000
    budget.approved_paise = 0
    budget.reserved_paise = 0
    db.session.commit()

    response = authenticated_api.post(
        f"{base_url}/api/simulator/preview",
        json={"amount_paise": amount_paise, "risk_score": risk_score},
        timeout=5,
    )

    assert response.status_code == 200
    result = response.json()
    assert result["level"] == expected_level
    assert result["budget_shortfall_paise"] == expected_shortfall
    if expected_level == "blocked":
        assert result["available_budget_paise"] == 358_057_000
        assert result["projected_remaining_paise"] == 0
        assert "exceeds the available department budget" in result["recommendation"]
        assert format_inr(expected_shortfall) in result["recommendation"]


@pytest.mark.api
@pytest.mark.parametrize(
    ("amount_paise", "expected_level"),
    [
        (4_999_999, "automatic"),
        (5_000_000, "automatic"),
        (5_000_001, "manager"),
        (9_999_999, "manager"),
        (10_000_000, "manager"),
        (10_000_001, "senior"),
    ],
)
def test_simulator_preserves_paise_precision_at_policy_boundaries(
    authenticated_api, base_url, amount_paise, expected_level
):
    response = authenticated_api.post(
        f"{base_url}/api/simulator/preview",
        json={"amount_paise": amount_paise},
        timeout=5,
    )
    assert response.status_code == 200
    assert response.json()["level"] == expected_level
