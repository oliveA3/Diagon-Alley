from django.contrib import admin
from .models import Store, Product, WarehouseItem, InventoryItem

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "store", "price")

    def save_model(self, request, obj, form, change):
        if obj.base_stock is None:
            obj.base_stock = Product.default_base_stock_for_store(obj.store)
        super().save_model(request, obj, form, change)
        # If new product, create WarehouseItem
        if not change:
            WarehouseItem.objects.create(
                product=obj,
                store=obj.store,
                stock=obj.base_stock,
                available=True,
                shopkeeper_enabled=True,
            )

admin.site.register(Store)
admin.site.register(WarehouseItem)
admin.site.register(InventoryItem)