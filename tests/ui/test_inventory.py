import pytest
from playwright.sync_api import expect

from pages.inventory_page import InventoryPage

pytestmark = [pytest.mark.ui, pytest.mark.regression]


@pytest.mark.parametrize(
    "option, key, reverse",
    [
        ("name_asc", "names", False),
        ("name_desc", "names", True),
        ("price_asc", "prices", False),
        ("price_desc", "prices", True),
    ],
)
def test_sorting(logged_in_page, option, key, reverse):
    inventory = InventoryPage(logged_in_page)
    inventory.sort_by(option)

    values = inventory.item_names() if key == "names" else inventory.item_prices()
    assert values == sorted(values, reverse=reverse), f"{option} sort is wrong: {values}"


@pytest.mark.smoke
def test_add_and_remove_updates_cart_badge(logged_in_page):
    inventory = InventoryPage(logged_in_page)

    inventory.add_to_cart("Sauce Labs Backpack")
    inventory.add_to_cart("Sauce Labs Bike Light")
    expect(inventory.cart_badge).to_have_text("2")

    inventory.remove_from_cart("Sauce Labs Backpack")
    expect(inventory.cart_badge).to_have_text("1")

    inventory.remove_from_cart("Sauce Labs Bike Light")
    expect(inventory.cart_badge).to_be_hidden()
