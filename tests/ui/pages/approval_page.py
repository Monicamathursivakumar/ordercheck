from selenium.webdriver.common.by import By

from tests.ui.pages.base_page import BasePage


class ApprovalPage(BasePage):
    def load(self):
        return self.open("/approvals")

    def _card(self, order_number):
        def find_card(driver):
            for card in driver.find_elements(By.CSS_SELECTOR, "article.approval-card"):
                if card.find_element(By.CSS_SELECTOR, "h2").text.strip() == order_number:
                    return card
            return False

        return self.wait.until(find_card)

    def approve(self, order_number):
        self._card(order_number).find_element(
            By.CSS_SELECTOR, "[data-testid=approve-order]"
        ).click()
        self.wait.until(
            lambda driver: any(
                message.text.strip() == "Purchase approved."
                for message in driver.find_elements(By.CSS_SELECTOR, ".flash.success")
            )
        )
