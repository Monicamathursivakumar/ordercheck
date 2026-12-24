from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as expected
from selenium.webdriver.support.ui import WebDriverWait


class BasePage:
    def __init__(self, driver, base_url, timeout=10):
        self.driver = driver
        self.base_url = base_url.rstrip("/")
        self.wait = WebDriverWait(driver, timeout)

    def open(self, path):
        self.driver.get(f"{self.base_url}{path}")
        self.driver.execute_script(
            "const style = document.createElement('style');"
            "style.textContent = '.reveal{opacity:1!important;transform:none!important;"
            "transition:none!important}';"
            "document.head.appendChild(style);"
        )
        return self

    def visible(self, locator):
        return self.wait.until(expected.visibility_of_element_located(locator))

    def clickable(self, locator):
        return self.wait.until(expected.element_to_be_clickable(locator))

    def click(self, locator):
        self.clickable(locator).click()

    def fill(self, locator, value):
        element = self.visible(locator)
        element.clear()
        element.send_keys(value)
        return element

    def text(self, locator):
        return self.visible(locator).text.strip()

    def page_heading(self):
        return self.text((By.CSS_SELECTOR, "main h1"))
