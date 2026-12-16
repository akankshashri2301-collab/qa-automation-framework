"""Central settings, read from environment variables so CI and local runs can differ without code changes."""
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TEST_DATA_DIR = ROOT_DIR / "test_data"
SCREENSHOT_DIR = ROOT_DIR / "screenshots"

UI_BASE_URL = os.getenv("UI_BASE_URL", "https://www.saucedemo.com")
API_BASE_URL = os.getenv("API_BASE_URL", "https://restful-booker.herokuapp.com")

BROWSER = os.getenv("BROWSER", "chromium")
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"
DEFAULT_TIMEOUT_MS = int(os.getenv("DEFAULT_TIMEOUT_MS", "10000"))
API_TIMEOUT_S = int(os.getenv("API_TIMEOUT_S", "15"))

# Public demo credentials published on saucedemo.com itself
STANDARD_USER = os.getenv("SAUCE_USER", "standard_user")
SAUCE_PASSWORD = os.getenv("SAUCE_PASSWORD", "secret_sauce")
