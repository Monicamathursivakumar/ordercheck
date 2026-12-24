import pytest

from app import db
from app.models.core import Cart, PurchaseOrder
from tests.ui.pages.cart_page import CartPage
from tests.ui.pages.catalogue_page import CataloguePage
from tests.ui.pages.login_page import LoginPage


pytestmark = pytest.mark.ui


def test_employee_submits_purchase_and_sees_persisted_request(
    browser, base_url, seeded, app_context
):
    employee = seeded["users"]["employee"]
    product = seeded["products"]["standard"]
    stock_before = product.physical_stock

    login = LoginPage(browser, base_url).load()
    login.sign_in(employee.email, seeded["password"])
    login.wait_for_dashboard()
    CataloguePage(browser, base_url).load().add_to_cart(product.name)

    cart = CartPage(browser, base_url).load()
    assert cart.quantity(product.name) == "1"
    status = cart.submit_purchase("Replace the damaged shared team monitor.")
    assert status == "Automatically Approved"

    db.session.commit()
    db.session.expire_all()
    order = PurchaseOrder.query.filter_by(requester_id=employee.id).one()
    cart_record = Cart.query.filter_by(user_id=employee.id).one()
    db.session.refresh(product)
    db.session.refresh(employee.department.budget)
    assert order.status == status
    assert order.total_paise == product.unit_price_paise
    assert not cart_record.items
    assert product.physical_stock == stock_before - 1
    assert employee.department.budget.approved_paise == order.total_paise
