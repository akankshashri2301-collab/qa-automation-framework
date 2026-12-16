import re

from playwright.sync_api import Page, expect

from utils import config


class BasePage:
    """Common helpers shared by every page object."""

    path = "/"

    def __init__(self, page: Page):
        self.page = page
        self.page.set_default_timeout(config.DEFAULT_TIMEOUT_MS)

    def open(self):
        self.page.goto(f"{config.UI_BASE_URL}{self.path}")
        return self

    def by_test_id(self, test_id: str):
        # Sauce Demo exposes stable data-test attributes; prefer them over CSS/XPath
        return self.page.locator(f"[data-test='{test_id}']")

    def expect_url_contains(self, fragment: str):
        expect(self.page).to_have_url(re.compile(re.escape(fragment)))
