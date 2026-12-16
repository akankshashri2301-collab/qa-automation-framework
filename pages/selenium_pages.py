"""Selenium WebDriver page objects for https://the-internet.herokuapp.com

Kept alongside the Playwright pages to show the same Page Object Model pattern
in Selenium, with explicit waits instead of sleeps.
"""
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

BASE_URL = "https://the-internet.herokuapp.com"


class SeleniumBasePage:
    path = "/"

    def __init__(self, driver: WebDriver, timeout: int = 10):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def open(self):
        self.driver.get(f"{BASE_URL}{self.path}")
        return self

    def visible(self, locator):
        return self.wait.until(EC.visibility_of_element_located(locator))

    def clickable(self, locator):
        return self.wait.until(EC.element_to_be_clickable(locator))


class SecureLoginPage(SeleniumBasePage):
    path = "/login"
    USERNAME = (By.ID, "username")
    PASSWORD = (By.ID, "password")
    SUBMIT = (By.CSS_SELECTOR, "button[type='submit']")
    FLASH = (By.ID, "flash")
    LOGOUT = (By.CSS_SELECTOR, "a[href='/logout']")

    def login(self, username: str, password: str):
        self.visible(self.USERNAME).send_keys(username)
        self.driver.find_element(*self.PASSWORD).send_keys(password)
        self.clickable(self.SUBMIT).click()

    def flash_text(self) -> str:
        return self.visible(self.FLASH).text


class DynamicLoadingPage(SeleniumBasePage):
    path = "/dynamic_loading/2"
    START = (By.CSS_SELECTOR, "#start button")
    RESULT = (By.CSS_SELECTOR, "#finish h4")

    def start_and_get_result(self) -> str:
        self.clickable(self.START).click()
        return self.visible(self.RESULT).text


class DropdownPage(SeleniumBasePage):
    path = "/dropdown"
    DROPDOWN = (By.ID, "dropdown")

    def choose(self, visible_text: str) -> str:
        select = Select(self.visible(self.DROPDOWN))
        select.select_by_visible_text(visible_text)
        return select.first_selected_option.text


class CheckboxesPage(SeleniumBasePage):
    path = "/checkboxes"
    BOXES = (By.CSS_SELECTOR, "#checkboxes input[type='checkbox']")

    def boxes(self):
        self.visible(self.BOXES)
        return self.driver.find_elements(*self.BOXES)
