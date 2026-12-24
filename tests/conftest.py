import threading
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from werkzeug.serving import make_server

from app import create_app, db
from tests.fixtures.products import create_products
from tests.fixtures.policies import create_policy
from tests.fixtures.users import TEST_PASSWORD, create_users


def pytest_addoption(parser):
    parser.addoption(
        "--browser",
        choices=("chrome", "edge"),
        default="chrome",
        help="Browser used by Selenium UI tests.",
    )
    parser.addoption(
        "--headed",
        action="store_true",
        default=False,
        help="Show the browser window instead of running headless.",
    )


@pytest.fixture
def app(tmp_path):
    database_path = (tmp_path / "ordercheck-test.sqlite").as_posix()
    test_config = type(
        "TemporaryTestConfig",
        (),
        {
            "TESTING": True,
            "SECRET_KEY": "pytest-only-secret",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_path}",
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
            "WTF_CSRF_ENABLED": True,
            "DEMO_LOGIN_ENABLED": False,
        },
    )
    application = create_app(test_config)
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def app_context(app):
    with app.app_context():
        yield
        db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seeded(app_context):
    users = create_users()
    products = create_products()
    policy = create_policy()
    db.session.commit()
    return {
        **users,
        **products,
        "policy": policy,
        "password": TEST_PASSWORD,
    }


@pytest.fixture
def database_session(app_context):
    return db.session


@pytest.fixture
def base_url(app, seeded):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)
    server.server_close()


@pytest.fixture
def api_factory(base_url, seeded):
    sessions = []

    def login_as(user_key="employee"):
        user = seeded["users"][user_key]
        session = requests.Session()
        sessions.append(session)
        response = session.post(
            f"{base_url}/api/auth/login",
            json={"email": user.email, "password": seeded["password"]},
            timeout=5,
        )
        return session, response

    yield login_as
    for session in sessions:
        session.close()


@pytest.fixture
def authenticated_api(api_factory):
    session, response = api_factory()
    assert response.status_code == 200
    return session


@pytest.fixture
def browser(request):
    browser_name = request.config.getoption("--browser")
    headed = request.config.getoption("--headed")
    if browser_name == "edge":
        options = EdgeOptions()
        options.page_load_strategy = "eager"
        if not headed:
            options.add_argument("--headless=new")
        options.add_argument("--window-size=1440,1000")
        driver = webdriver.Edge(options=options)
    else:
        options = ChromeOptions()
        options.page_load_strategy = "eager"
        if not headed:
            options.add_argument("--headless=new")
        options.add_argument("--window-size=1440,1000")
        options.add_argument("--disable-gpu")
        driver = webdriver.Chrome(options=options)

    driver.set_page_load_timeout(30)
    yield driver
    driver.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed or "browser" not in item.fixturenames:
        return

    driver = item.funcargs.get("browser")
    if driver is None:
        return
    driver.execute_script(
        "document.querySelectorAll('input[type=password], input[type=email]')"
        ".forEach(input => input.value = '')"
    )
    evidence_dir = Path(__file__).resolve().parents[1] / "qa" / "screenshots"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    test_id = item.nodeid.replace("/", "_").replace("\\", "_").replace("::", "_")
    image_path = evidence_dir / f"{test_id}_{timestamp}.png"
    driver.save_screenshot(str(image_path))

    messages = []
    for selector in ("[role=alert]", ".flash.danger", ".error", ".invalid-feedback"):
        for element in driver.find_elements("css selector", selector):
            if element.is_displayed() and element.text.strip():
                messages.append(element.text.strip())
    page_path = urlsplit(driver.current_url).path
    image_path.with_suffix(".txt").write_text(
        f"Test: {item.nodeid}\nPage: {page_path}\n"
        f"Visible errors: {' | '.join(messages) if messages else 'None found'}\n",
        encoding="utf-8",
    )
