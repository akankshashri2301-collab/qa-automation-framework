import pytest

from pages.selenium_pages import (CheckboxesPage, DropdownPage, DynamicLoadingPage,
                                  SecureLoginPage)

pytestmark = [pytest.mark.ui, pytest.mark.selenium]


@pytest.mark.smoke
def test_secure_login_and_logout(driver):
    page = SecureLoginPage(driver).open()
    page.login("tomsmith", "SuperSecretPassword!")
    assert "You logged into a secure area!" in page.flash_text()

    page.clickable(page.LOGOUT).click()
    assert "You logged out of the secure area!" in page.flash_text()


@pytest.mark.regression
@pytest.mark.parametrize(
    "username, password, message",
    [
        ("wronguser", "SuperSecretPassword!", "Your username is invalid!"),
        ("tomsmith", "wrongpassword", "Your password is invalid!"),
    ],
    ids=["bad_username", "bad_password"],
)
def test_secure_login_errors(driver, username, password, message):
    page = SecureLoginPage(driver).open()
    page.login(username, password)
    assert message in page.flash_text()


@pytest.mark.regression
def test_element_rendered_after_async_load(driver):
    # Explicit wait handles the loading spinner - no time.sleep()
    assert DynamicLoadingPage(driver).open().start_and_get_result() == "Hello World!"


@pytest.mark.regression
@pytest.mark.parametrize("option", ["Option 1", "Option 2"])
def test_dropdown_selection(driver, option):
    assert DropdownPage(driver).open().choose(option) == option


@pytest.mark.regression
def test_checkbox_toggle(driver):
    page = CheckboxesPage(driver).open()
    first, second = page.boxes()
    if not first.is_selected():
        first.click()
    if second.is_selected():
        second.click()
    assert first.is_selected() and not second.is_selected()
