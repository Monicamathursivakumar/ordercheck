from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as expected
from selenium.webdriver.support.ui import Select

from tests.ui.pages.base_page import BasePage


class CataloguePage(BasePage):
    SEARCH = (By.CSS_SELECTOR, "[data-testid=product-search]")
    PRODUCT_CARDS = (By.CSS_SELECTOR, ".catalogue-grid .product-card")

    def load(self):
        return self.open("/products")

    def search(self, query):
        field = self.fill(self.SEARCH, query)
        field.send_keys(Keys.ENTER)
        self.wait.until(expected.url_contains("/products?"))
        self.wait.until(
            lambda _: self.visible(self.SEARCH).get_attribute("value") == query
        )

    def choose_category(self, name):
        Select(self.visible((By.NAME, "category"))).select_by_visible_text(name)
        self.click((By.CSS_SELECTOR, ".catalogue-toolbar button[type=submit]"))
        self.wait.until(expected.url_contains("category="))
        self.wait.until(
            lambda _: Select(self.visible((By.NAME, "category"))).first_selected_option.text
            == name
        )

    def sort_by(self, value):
        Select(self.visible((By.NAME, "sort"))).select_by_value(value)
        self.click((By.CSS_SELECTOR, ".catalogue-toolbar button[type=submit]"))
        self.wait.until(expected.url_contains("sort="))
        self.wait.until(
            lambda _: Select(self.visible((By.NAME, "sort")))
            .first_selected_option.get_attribute("value") == value
        )

    def product_names(self):
        self.wait.until(
            lambda driver: driver.find_elements(*self.PRODUCT_CARDS)
            or driver.find_elements(By.CSS_SELECTOR, ".empty-state")
        )
        return [
            card.find_element(By.CSS_SELECTOR, "h3").text.strip()
            for card in self.driver.find_elements(*self.PRODUCT_CARDS)
        ]

    def _card(self, product_name):
        def find_card(driver):
            for card in driver.find_elements(*self.PRODUCT_CARDS):
                if card.find_element(By.CSS_SELECTOR, "h3").text.strip() == product_name:
                    return card
            return False

        return self.wait.until(find_card)

    def add_to_cart(self, product_name):
        card = self._card(product_name)
        button = card.find_element(By.CSS_SELECTOR, "[data-testid=add-to-cart]")
        button.click()
        self.wait.until(lambda _: button.text.strip() == "Added")

    def open_product(self, product_name):
        self._card(product_name).find_element(By.CSS_SELECTOR, "h3 a").click()
