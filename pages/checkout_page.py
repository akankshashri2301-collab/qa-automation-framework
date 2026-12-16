import re

from pages.base_page import BasePage


class CheckoutPage(BasePage):
    """Covers the three checkout steps: your information, overview and complete."""

    path = "/checkout-step-one.html"

    def fill_information(self, first_name: str, last_name: str, postal_code: str):
        self.by_test_id("firstName").fill(first_name)
        self.by_test_id("lastName").fill(last_name)
        self.by_test_id("postalCode").fill(postal_code)
        self.by_test_id("continue").click()

    @property
    def error_message(self):
        return self.by_test_id("error")

    def _amount(self, test_id: str) -> float:
        text = self.by_test_id(test_id).inner_text()
        return float(re.search(r"\$([\d.]+)", text).group(1))

    def item_total(self) -> float:
        return self._amount("subtotal-label")

    def tax(self) -> float:
        return self._amount("tax-label")

    def grand_total(self) -> float:
        return self._amount("total-label")

    def line_item_prices(self) -> list[float]:
        return [float(p.replace("$", "")) for p in self.by_test_id("inventory-item-price").all_inner_texts()]

    def finish(self):
        self.by_test_id("finish").click()

    @property
    def complete_header(self):
        return self.by_test_id("complete-header")
