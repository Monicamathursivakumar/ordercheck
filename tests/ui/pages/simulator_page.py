from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as expected

from tests.ui.pages.base_page import BasePage


class SimulatorPage(BasePage):
    RESULT = (By.ID, "sim-result")

    def load(self):
        return self.open("/simulator")

    def simulate(self, amount, risk_score=0, split=False, duplicate=False):
        self.fill((By.ID, "sim-amount"), str(amount))
        self.fill((By.ID, "sim-risk"), str(risk_score))
        for element_id, should_check in (
            ("sim-split", split),
            ("sim-duplicate", duplicate),
        ):
            checkbox = self.visible((By.ID, element_id))
            if checkbox.is_selected() != should_check:
                checkbox.click()
        self.click((By.CSS_SELECTOR, "#simulator-form button[type=submit]"))
        self.wait.until(
            expected.visibility_of_element_located((By.CSS_SELECTOR, "#sim-result h2"))
        )
        return self.text((By.CSS_SELECTOR, "#sim-result h2")).lower()
