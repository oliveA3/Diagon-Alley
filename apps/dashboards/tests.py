from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from apps.dashboards.forms import ProductCreationForm, ProductUpdateForm
from apps.maintenance.tasks import reset_stock
from apps.stores.models import Product, Store, WarehouseItem
from apps.users.models import CustomUser


class ShopkeeperMaintenanceTests(TestCase):
    def setUp(self):
        self.shopkeeper = CustomUser.objects.create_user(
            username="shopkeeper",
            password="test-password",
            full_name="Shopkeeper",
            role="shopkeeper",
        )

    @patch("apps.dashboards.shop_views.maintenance.run_maintenance")
    def test_shopkeeper_can_run_maintenance(self, run_maintenance):
        self.client.force_login(self.shopkeeper)

        response = self.client.post(reverse("shopkeeper_update_expires"))

        self.assertRedirects(response, reverse("shopkeeper_dashboard"))
        run_maintenance.assert_called_once_with()


class ProductCreationStockTests(TestCase):
    def setUp(self):
        self.store = Store.objects.create(name="Honeydukes", description="")

    def product_data(self):
        return {
            "name": "New Sweet",
            "description": "Test description",
            "price": 10,
            "base_stock": 15,
            "duration_days": 1,
            "uses": "",
            "stackable": "",
            "product_type": "misc",
            "stock": 3,
            "available": "on",
        }

    def test_fixed_stock_store_uses_base_stock_for_new_product(self):
        data = self.product_data()
        data["stock"] = ""
        form = ProductCreationForm(data, store=self.store)

        self.assertTrue(form.is_valid(), form.errors)
        product = form.save()

        self.assertEqual(product.base_stock, 15)
        self.assertEqual(product.warehouse_item.stock, 15)

    def test_other_store_keeps_entered_warehouse_stock(self):
        store = Store.objects.create(name="Ollivander's", description="")
        data = self.product_data()
        data["base_stock"] = ""
        form = ProductCreationForm(data, store=store)

        self.assertTrue(form.is_valid(), form.errors)
        product = form.save()
        warehouse_item = WarehouseItem.objects.get(product=product)

        self.assertIsNone(product.base_stock)
        self.assertEqual(warehouse_item.stock, 3)

    def test_update_changes_restock_stock_and_keeps_manual_disable(self):
        product = self.create_product()
        warehouse_item = WarehouseItem.objects.create(
            product=product,
            store=self.store,
            stock=4,
            available=True,
            shopkeeper_enabled=True,
        )
        data = self.product_data()
        data.update(
            {
                "name": product.name,
                "base_stock": 20,
                "stock": 4,
                "available": "",
            }
        )
        form = ProductUpdateForm(data, instance=product)

        self.assertTrue(form.is_valid(), form.errors)
        updated_product = form.save()
        warehouse_item.refresh_from_db()

        self.assertEqual(updated_product.base_stock, 20)
        self.assertEqual(warehouse_item.stock, 4)
        self.assertFalse(warehouse_item.shopkeeper_enabled)
        self.assertFalse(warehouse_item.available)

        reset_stock()
        warehouse_item.refresh_from_db()
        self.assertEqual(warehouse_item.stock, 20)
        self.assertFalse(warehouse_item.available)

    def create_product(self):
        return Product.objects.create(
            name="Existing Sweet",
            description="Test description",
            price=10,
            base_stock=15,
            store=self.store,
            product_type="misc",
            duration_days=1,
        )
