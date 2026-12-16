import pytest
from playwright.sync_api import expect

from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage
from tests.conftest import load_json

USERS = load_json("users.json")

pytestmark = pytest.mark.ui


@pytest.mark.smoke
@pytest.mark.parametrize("user", USERS["valid"], ids=lambda u: u["username"])
def test_valid_login_lands_on_inventory(page, user):
    LoginPage(page).open().login(user["username"], user["password"])

    inventory = InventoryPage(page)
    inventory.expect_url_contains("/inventory.html")
    expect(inventory.title).to_have_text("Products")
    expect(inventory.items).to_have_count(6)


@pytest.mark.regression
@pytest.mark.parametrize("case", USERS["invalid"], ids=lambda c: c["case"])
def test_invalid_login_shows_error(page, case):
    login = LoginPage(page).open()
    login.login(case["username"], case["password"])

    expect(login.error_message).to_be_visible()
    expect(login.error_message).to_contain_text(case["error"])
    login.expect_url_contains("saucedemo.com/")


@pytest.mark.regression
def test_inventory_is_protected_without_login(page):
    InventoryPage(page).open()
    expect(LoginPage(page).error_message).to_contain_text("You can only access '/inventory.html' when you are logged in")
