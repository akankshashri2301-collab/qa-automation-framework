from pages.base_page import BasePage


class CartPage(BasePage):
    path = "/cart.html"

    def item_names(self) -> list[str]:
        return self.by_test_id("inventory-item-name").all_inner_texts()

    def checkout(self):
        self.by_test_id("checkout").click()

    def continue_shopping(self):
        self.by_test_id("continue-shopping").click()
