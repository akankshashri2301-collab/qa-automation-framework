import pytest
from playwright.sync_api import expect

from pages.cart_page import CartPage
from pages.checkout_page import CheckoutPage
from pages.inventory_page import InventoryPage

pytestmark = pytest.mark.ui

PRODUCTS = ["Sauce Labs Backpack", "Sauce Labs Fleece Jacket"]


@pytest.mark.smoke
def test_end_to_end_checkout(logged_in_page):
    inventory = InventoryPage(logged_in_page)
    for product in PRODUCTS:
        inventory.add_to_cart(product)
    inventory.go_to_cart()

    cart = CartPage(logged_in_page)
    assert sorted(cart.item_names()) == sorted(PRODUCTS)
    cart.checkout()

    checkout = CheckoutPage(logged_in_page)
    checkout.fill_information("Akanksha", "QA", "823001")

    # Price math: item total = sum of lines, grand total = item total + tax
    assert checkout.item_total() == pytest.approx(sum(checkout.line_item_prices()))
    assert checkout.grand_total() == pytest.approx(checkout.item_total() + checkout.tax(), abs=0.01)

    checkout.finish()
    expect(checkout.complete_header).to_have_text("Thank you for your order!")
    expect(inventory.cart_badge).to_be_hidden()


@pytest.mark.regression
@pytest.mark.parametrize(
    "first, last, postal, error",
    [
        ("", "QA", "823001", "First Name is required"),
        ("Akanksha", "", "823001", "Last Name is required"),
        ("Akanksha", "QA", "", "Postal Code is required"),
    ],
    ids=["missing_first_name", "missing_last_name", "missing_postal_code"],
)
def test_checkout_form_validation(logged_in_page, first, last, postal, error):
    inventory = InventoryPage(logged_in_page)
    inventory.add_to_cart("Sauce Labs Onesie")
    inventory.go_to_cart()
    CartPage(logged_in_page).checkout()

    checkout = CheckoutPage(logged_in_page)
    checkout.fill_information(first, last, postal)
    expect(checkout.error_message).to_contain_text(error)
