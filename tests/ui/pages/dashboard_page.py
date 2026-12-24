from selenium.webdriver.common.by import By

from tests.ui.pages.base_page import BasePage


class DashboardPage(BasePage):
    def load(self):
        return self.open("/")

    def open_section(self, name):
        self.click((By.LINK_TEXT, name))

    def logout(self):
        self.click((By.CSS_SELECTOR, "a.logout"))
