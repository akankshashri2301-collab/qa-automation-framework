import json
import sqlite3
from datetime import datetime

import pytest

from utils import config
from utils.api_client import BookerClient
from utils.etl import build_source, run_etl


def load_json(name: str):
    with open(config.TEST_DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


# ----------------------------------------------------------------------------
# UI fixtures (pytest-playwright provides `page`; we tune it here)
# ----------------------------------------------------------------------------
@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    return {**browser_type_launch_args, "headless": config.HEADLESS}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "viewport": {"width": 1366, "height": 768}}


@pytest.fixture
def logged_in_page(page):
    """A page that is already past the login screen."""
    from pages.inventory_page import InventoryPage
    from pages.login_page import LoginPage

    LoginPage(page).open().login(config.STANDARD_USER, config.SAUCE_PASSWORD)
    InventoryPage(page).expect_url_contains("/inventory.html")
    return page


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Save a full-page screenshot whenever a UI test fails."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and "page" in item.fixturenames:
        page = item.funcargs.get("page")
        if page:
            config.SCREENSHOT_DIR.mkdir(exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = config.SCREENSHOT_DIR / f"{item.name}_{stamp}.png"
            page.screenshot(path=str(path), full_page=True)
            report.sections.append(("screenshot", str(path)))


# ----------------------------------------------------------------------------
# API fixtures
# ----------------------------------------------------------------------------
@pytest.fixture(scope="session")
def api():
    return BookerClient()


@pytest.fixture(scope="session")
def auth_api():
    client = BookerClient()
    response = client.create_token()
    assert response.status_code == 200 and client.token, "could not create auth token"
    return client


@pytest.fixture
def new_booking(auth_api):
    """Create a booking for the test and delete it afterwards."""
    payload = load_json("bookings.json")[0]
    response = auth_api.create_booking(payload)
    assert response.status_code == 200
    booking_id = response.json()["bookingid"]
    yield booking_id, payload
    auth_api.delete_booking(booking_id)


# ----------------------------------------------------------------------------
# Data validation fixtures
# ----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def db():
    conn = sqlite3.connect(":memory:")
    build_source(conn)
    run_etl(conn)
    yield conn
    conn.close()
