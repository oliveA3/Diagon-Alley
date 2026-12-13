from django.test import TestCase

from apps.stores.models import Product, Store, WarehouseItem
from apps.maintenance.tasks import reset_stock


class ResetStockTests(TestCase):
    def setUp(self):
        self.store = Store.objects.create(name="Test Store", description="")

    def create_warehouse_item(
        self, product_id, product_type, stock, available, base_stock=None
    ):
        product = Product.objects.create(
            id=product_id,
            name=f"Product {product_id}",
            description="",
            price=10,
            base_stock=base_stock,
            store=self.store,
            product_type=product_type,
            duration_days=1,
        )
        return WarehouseItem.objects.create(
            product=product,
            store=self.store,
            stock=stock,
            available=available,
        )

    def test_misc_product_marked_unavailable_stays_unavailable(self):
        item = self.create_warehouse_item(20, "misc", 5, False)

        reset_stock()

        item.refresh_from_db()
        self.assertEqual(item.stock, 5)
        self.assertFalse(item.available)

    def test_fixed_stock_products_are_restocked_and_made_available(self):
        book = self.create_warehouse_item(15, "wheezes", 2, False, base_stock=10)
        parchment = self.create_warehouse_item(
            18, "wheezes", 1, False, base_stock=5
        )
        candy = self.create_warehouse_item(20, "misc", 0, False, base_stock=15)

        reset_stock()

        for item, expected_stock in (
            (book, 10),
            (parchment, 5),
            (candy, 15),
        ):
            item.refresh_from_db()
            self.assertEqual(item.stock, expected_stock)
            self.assertTrue(item.available)

    def test_manual_unavailability_survives_restock(self):
        item = self.create_warehouse_item(
            21, "misc", 3, False, base_stock=15
        )
        item.shopkeeper_enabled = False
        item.save(update_fields=["shopkeeper_enabled"])

        reset_stock()

        item.refresh_from_db()
        self.assertEqual(item.stock, 15)
        self.assertFalse(item.available)
