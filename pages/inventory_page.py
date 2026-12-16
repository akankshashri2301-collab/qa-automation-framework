from pages.base_page import BasePage


class InventoryPage(BasePage):
    path = "/inventory.html"

    SORT_OPTIONS = {
        "name_asc": "az",
        "name_desc": "za",
        "price_asc": "lohi",
        "price_desc": "hilo",
    }

    @property
    def title(self):
        return self.by_test_id("title")

    @property
    def items(self):
        return self.by_test_id("inventory-item")

    @property
    def cart_badge(self):
        return self.by_test_id("shopping-cart-badge")

    def item_names(self) -> list[str]:
        return self.by_test_id("inventory-item-name").all_inner_texts()

    def item_prices(self) -> list[float]:
        return [float(p.replace("$", "")) for p in self.by_test_id("inventory-item-price").all_inner_texts()]

    def sort_by(self, option: str):
        self.by_test_id("product-sort-container").select_option(self.SORT_OPTIONS[option])

    def add_to_cart(self, product_name: str):
        slug = product_name.lower().replace(" ", "-")
        self.by_test_id(f"add-to-cart-{slug}").click()

    def remove_from_cart(self, product_name: str):
        slug = product_name.lower().replace(" ", "-")
        self.by_test_id(f"remove-{slug}").click()

    def cart_count(self) -> int:
        return int(self.cart_badge.inner_text()) if self.cart_badge.is_visible() else 0

    def go_to_cart(self):
        self.by_test_id("shopping-cart-link").click()
