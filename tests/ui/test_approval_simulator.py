import pytest

from app import db
from app.models.core import ApprovalRecord, PurchaseOrder
from tests.fixtures.orders import create_order
from tests.ui.pages.approval_page import ApprovalPage
from tests.ui.pages.login_page import LoginPage
from tests.ui.pages.simulator_page import SimulatorPage


pytestmark = pytest.mark.ui


def test_manager_approves_pending_purchase_in_browser(
    browser, base_url, seeded, app_context
):
    product = seeded["products"]["standard"]
    product.unit_price_paise = 5_000_100
    order = create_order(
        seeded,
        status="Pending Manager",
        total_paise=product.unit_price_paise,
        items=[("standard", 1)],
    )
    db.session.commit()
    order_id = order.id
    order_number = order.order_number
    manager_id = seeded["users"]["manager"].id

    manager = seeded["users"]["manager"]
    login = LoginPage(browser, base_url).load()
    login.sign_in(manager.email, seeded["password"])
    login.wait_for_dashboard()
    ApprovalPage(browser, base_url).load().approve(order_number)

    db.session.remove()
    approved_order = db.session.get(PurchaseOrder, order_id)
    assert approved_order.status == "Approved"
    assert approved_order.manager_id == manager_id
    assert ApprovalRecord.query.filter_by(order_id=order_id, action="approve").count() == 1


def test_simulator_shows_decision_without_changing_purchase_data(
    browser, base_url, seeded, app_context
):
    employee = seeded["users"]["employee"]
    product = seeded["products"]["standard"]
    budget = employee.department.budget
    starting_orders = PurchaseOrder.query.count()
    starting_stock = product.physical_stock
    starting_reserved_stock = product.reserved_stock
    starting_approved = budget.approved_paise
    starting_reserved_budget = budget.reserved_paise

    login = LoginPage(browser, base_url).load()
    login.sign_in(employee.email, seeded["password"])
    login.wait_for_dashboard()
    result = SimulatorPage(browser, base_url).load().simulate(1_000)

    assert result == "automatic"
    db.session.expire_all()
    assert PurchaseOrder.query.count() == starting_orders
    assert product.physical_stock == starting_stock
    assert product.reserved_stock == starting_reserved_stock
    assert budget.approved_paise == starting_approved
    assert budget.reserved_paise == starting_reserved_budget
