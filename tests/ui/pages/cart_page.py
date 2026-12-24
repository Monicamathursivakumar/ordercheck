from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as expected

from tests.ui.pages.base_page import BasePage


class CartPage(BasePage):
    ROWS = (By.CSS_SELECTOR, ".cart-panel .cart-row")
    EMPTY = (By.CSS_SELECTOR, ".cart-panel .empty-state")

    def load(self):
        return self.open("/cart")

    def _row(self, product_name):
        for row in self.driver.find_elements(*self.ROWS):
            if row.find_element(By.CSS_SELECTOR, "h3").text.strip() == product_name:
                return row
        raise AssertionError(f"Cart item not displayed: {product_name}")

    def quantity(self, product_name):
        return self._row(product_name).find_element(
            By.CSS_SELECTOR, "[data-testid=cart-quantity]"
        ).get_attribute("value")

    def set_quantity(self, product_name, quantity):
        row = self._row(product_name)
        field = row.find_element(By.CSS_SELECTOR, "[data-testid=cart-quantity]")
        field.clear()
        field.send_keys(str(quantity))
        field.send_keys(Keys.TAB)
        self.wait.until(
            lambda _: self.quantity(product_name) == str(quantity)
        )

    def remove(self, product_name):
        row = self._row(product_name)
        row.find_element(By.CSS_SELECTOR, ".remove-cart").click()
        self.wait.until(expected.visibility_of_element_located(self.EMPTY))

    def subtotal(self):
        return self.text((By.CSS_SELECTOR, ".order-summary h2"))

    def submit_purchase(self, justification):
        self.fill((By.NAME, "justification"), justification)
        self.click((By.CSS_SELECTOR, "[data-testid=checkout-button]"))
        return self.text((By.CSS_SELECTOR, "[data-testid=approval-status]"))
