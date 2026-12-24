import pytest

from app import db
from app.models.core import CartItem
from tests.ui.pages.catalogue_page import CataloguePage
from tests.ui.pages.login_page import LoginPage


pytestmark = pytest.mark.ui


def test_login_search_catalogue_and_add_product_persists_cart(
    browser, base_url, seeded, app_context
):
    employee = seeded["users"]["employee"]
    login = LoginPage(browser, base_url).load()
    login.sign_in(employee.email, "incorrect-password")
    assert "Invalid email or password." in login.visible(LoginPage.ERROR).text

    login.load().sign_in(employee.email, seeded["password"])
    login.wait_for_dashboard()

    catalogue = CataloguePage(browser, base_url).load()
    catalogue.search("QA Test Monitor")
    assert catalogue.product_names() == ["QA Test Monitor"]
    catalogue.add_to_cart("QA Test Monitor")

    db.session.expire_all()
    cart_item = CartItem.query.one()
    assert cart_item.product_id == seeded["products"]["standard"].id
    assert cart_item.quantity == 1
