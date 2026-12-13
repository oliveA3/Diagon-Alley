from django.test import TestCase

from types import SimpleNamespace

from apps.stores.models import Product, Store, WarehouseItem
from apps.stores.services import add_product_to_inventory
from apps.users.models import CustomUser


class WarehouseStockTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username="student",
            password="test-password",
            full_name="Student",
        )
        self.store = Store.objects.create(name="Honeydukes", description="")
        self.product = Product.objects.create(
            name="Test Sweet",
            description="",
            price=10,
            base_stock=15,
            store=self.store,
            product_type="misc",
            duration_days=1,
        )
        self.warehouse_item = WarehouseItem.objects.create(
            product=self.product,
            store=self.store,
            stock=1,
            available=True,
        )

    def test_last_purchase_marks_product_unavailable(self):
        added = add_product_to_inventory(
            SimpleNamespace(user=self.user), self.user, self.product
        )

        self.warehouse_item.refresh_from_db()
        self.assertTrue(added)
        self.assertEqual(self.warehouse_item.stock, 0)
        self.assertFalse(self.warehouse_item.available)
        self.assertTrue(self.warehouse_item.shopkeeper_enabled)
