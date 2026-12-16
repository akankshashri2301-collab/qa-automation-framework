import pytest
from selenium import webdriver

from utils import config


@pytest.fixture
def driver():
    """Selenium 4 resolves the browser driver automatically (Selenium Manager)."""
    if config.BROWSER == "firefox":
        options = webdriver.FirefoxOptions()
        if config.HEADLESS:
            options.add_argument("-headless")
        drv = webdriver.Firefox(options=options)
    else:
        options = webdriver.ChromeOptions()
        if config.HEADLESS:
            options.add_argument("--headless=new")
        options.add_argument("--window-size=1366,768")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        drv = webdriver.Chrome(options=options)
    yield drv
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Save a screenshot when a Selenium test fails."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and "driver" in item.fixturenames:
        drv = item.funcargs.get("driver")
        if drv:
            config.SCREENSHOT_DIR.mkdir(exist_ok=True)
            drv.save_screenshot(str(config.SCREENSHOT_DIR / f"{item.name}.png"))
