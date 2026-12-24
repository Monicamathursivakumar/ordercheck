from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as expected

from tests.ui.pages.base_page import BasePage


class LoginPage(BasePage):
    EMAIL = (By.CSS_SELECTOR, "[data-testid=login-email]")
    PASSWORD = (By.CSS_SELECTOR, "[data-testid=login-password]")
    SUBMIT = (By.CSS_SELECTOR, "[data-testid=login-submit]")
    ERROR = (By.CSS_SELECTOR, ".flash.danger")

    def load(self):
        return self.open("/login")

    def sign_in(self, email, password):
        self.fill(self.EMAIL, email)
        self.fill(self.PASSWORD, password)
        self.click(self.SUBMIT)
        return self

    def wait_for_dashboard(self):
        self.wait.until(expected.url_to_be(f"{self.base_url}/"))
        self.wait.until(expected.visibility_of_element_located(
            (By.CSS_SELECTOR, "main h1")
        ))
