import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as expected

from tests.ui.pages.login_page import LoginPage
from tests.ui.pages.simulator_page import SimulatorPage


pytestmark = pytest.mark.ui


def test_simulator_accepts_a_paise_amount_in_browser(browser, base_url, seeded):
    employee = seeded["users"]["employee"]
    login = LoginPage(browser, base_url).load()
    login.sign_in(employee.email, seeded["password"])
    login.wait_for_dashboard()

    simulator = SimulatorPage(browser, base_url).load()
    amount = simulator.fill((By.ID, "sim-amount"), "50000.01")
    simulator.click((By.CSS_SELECTOR, "#simulator-form button[type=submit]"))
    result = simulator.text((By.CSS_SELECTOR, "#sim-result h2")).lower()

    assert result == "manager"


def test_simulator_shows_client_side_errors_for_zero_empty_and_precise_input(
    browser, base_url, seeded
):
    employee = seeded["users"]["employee"]
    login = LoginPage(browser, base_url).load()
    login.sign_in(employee.email, seeded["password"])
    login.wait_for_dashboard()

    simulator = SimulatorPage(browser, base_url).load()
    browser.execute_script(
        "const form=document.getElementById('simulator-form');"
        "form.noValidate=true;"
        "document.getElementById('sim-amount').min='0';"
    )
    amount = simulator.visible((By.ID, "sim-amount"))
    submit = (By.CSS_SELECTOR, "#simulator-form button[type=submit]")
    error = (By.ID, "sim-error")

    for value, message in (
        ("0", "Purchase amount must be greater than zero."),
        ("", "Enter an amount with no more than two decimal places."),
        ("50000.001", "Enter an amount with no more than two decimal places."),
        ("-1", "Purchase amount must be greater than zero."),
    ):
        browser.execute_script(
            "arguments[0].value=arguments[1];", amount, value
        )
        simulator.click(submit)
        simulator.wait.until(
            expected.text_to_be_present_in_element(error, message)
        )
        assert simulator.text(error) == message
