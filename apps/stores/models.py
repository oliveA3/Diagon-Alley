from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta, date
from django.templatetags.static import static
from django.core.exceptions import ValidationError

User = get_user_model()

STORE_PRODUCT_MAP = {
    0: 'broom',
    1: 'pet',
    2: 'wand',
    3: 'wheezes',
    4: 'misc',
}


class Store(models.Model):
    name = models.CharField(max_length=150)
    description = models.TextField()
    discount = models.DecimalField(
        max_digits=4, decimal_places=2, blank=True, null=True)

    def __str__(self):
        return self.name

    @property
    def image_url(self):
        return static(f"imgs/signs/{self.id}.png")


class Product(models.Model):
    FIXED_STOCK_STORE_NAMES = ("Sortilegios Weasley", "Honeydukes")
    DEFAULT_BASE_STOCK = 15

    # Fields for all products
    name = models.CharField(max_length=130)
    description = models.TextField()
    price = models.PositiveIntegerField()
    base_stock = models.PositiveIntegerField(blank=True, null=True)

    store = models.ForeignKey(
        Store, on_delete=models.CASCADE, related_name='products'
    )

    PRODUCT_TYPES = [
        ('broom', 'Escoba'),
        ('pet', 'Mascota'),
        ('wand', 'Varita'),
        ('wheezes', 'Sortilegios'),
        ('misc', 'Miscelaneos'),
    ]
    product_type = models.CharField(
        max_length=20, choices=PRODUCT_TYPES, default='misc')

    duration_days = models.PositiveIntegerField()

    # For wands and brooms depends on the product, for wheezes = 1
    uses = models.PositiveIntegerField(null=True, blank=True)

    # Just wands and brooms are stackable
    stackable = models.BooleanField(default=False)

    @classmethod
    def default_base_stock_for_store(cls, store):
        if store.name in cls.FIXED_STOCK_STORE_NAMES:
            return cls.DEFAULT_BASE_STOCK
        return None

    def clean(self):
        errors = {}

        if self.product_type in ['broom', 'wand']:
            if not self.stackable:
                errors['stackable'] = "Las escobas y varitas deben ser acumulables."

            if not self.uses or self.uses <= 0:
                errors['uses'] = "Las escobas y varitas deben tener un número de usos mayor a 0."

        elif self.product_type == 'pet':
            if self.stackable:
                errors['stackable'] = "Las mascotas no pueden ser acumulables."

        elif self.product_type == 'wheezes':
            if self.uses != 1:
                errors['uses'] = "Los sortilegios deben tener exactamente 1 uso."

            if self.stackable:
                errors['stackable'] = "Los sortilegios no pueden ser acumulables."

        if errors:
            raise ValidationError(errors)

    @property
    def image_url(self):
        return static(f"imgs/products/{self.id}.png")

    def __str__(self):
        return self.name


class WarehouseItem(models.Model):
    product = models.OneToOneField(
        Product,
        on_delete=models.CASCADE,
        related_name='warehouse_item',
        primary_key=True
    )

    store = models.ForeignKey(
        Store,
        on_delete=models.CASCADE,
        related_name='warehouse_items'
    )
    stock = models.PositiveIntegerField(blank=True, null=True)
    available = models.BooleanField(default=True)
    shopkeeper_enabled = models.BooleanField(default=True)

    @property
    def current_price(self):
        if self.store.discount:
            return int(self.product.price - (self.product.price * self.store.discount))
        return self.product.price

    def __str__(self):
        return f"{self.product.name} en {self.store.name} - ({'Disponible' if self.available else 'Agotado'})"


class InventoryItem(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='inventory_items')
    product = models.ForeignKey(
        'Product', on_delete=models.CASCADE, related_name='inventory_items')
    store = models.ForeignKey(    
        'Store', on_delete=models.CASCADE, related_name='inventory_items')

    uses = models.PositiveIntegerField(null=True, blank=True)
    pur_date = models.DateField(auto_now_add=True)

    @property
    def ex_date(self):
        if self.product.duration_days:
            return self.pur_date + timedelta(days=self.product.duration_days)
        return None

    @property
    def is_near_ex(self):
        if not self.ex_date:
            return False

        today = timezone.now().date()
        delta_days = (self.ex_date - today).days
        return 0 <= delta_days <= 3

    def use(self):
        if self.uses is None or self.uses <= 0:
            return 'empty'

        self.uses -= 1
        if self.uses == 0:
            self.delete()
            return 'deleted'

        self.save()
        return 'used'

    def __str__(self):
        return f"{self.user.username} - {self.product.name}"
