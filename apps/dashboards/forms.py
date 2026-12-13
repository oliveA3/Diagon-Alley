from django import forms
from apps.stores.models import Store, Product, WarehouseItem


class StoreUpdateForm(forms.ModelForm):
    class Meta:
        model = Store
        fields = ["name", "description"]
        labels = {
            "name": "Nombre de la tienda",
            "description": "Descripción",
            "discount": "Descuento",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control"}),
            "discount": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].required = True
        self.fields["description"].required = True


class ProductCreationForm(forms.ModelForm):
    base_stock = forms.IntegerField(
        label="Stock de reposición",
        required=False,
        min_value=1,
        help_text="Cantidad que repondrá el mantenimiento.",
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    stock = forms.IntegerField(
        label="Stock actual",
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    available = forms.BooleanField(
        label="Permitir ventas después de reponer",
        required=False,
        help_text="Desmárcalo para mantener el producto no disponible tras la reposición.",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    stackable = forms.BooleanField(
        label="Acumulable",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def __init__(self, *args, store=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.store = store
        if store is not None:
            default_base_stock = Product.default_base_stock_for_store(store)
            self.fields["base_stock"].initial = default_base_stock
            self.fields["base_stock"].required = default_base_stock is not None

    class Meta:
        model = Product
        fields = [
            "name",
            "description",
            "price",
            "base_stock",
            "duration_days",
            "uses",
            "stackable",
            "product_type",
        ]
        labels = {
            "name": "Nombre del producto",
            "description": "Descripción",
            "price": "Precio",
            "base_stock": "Stock de reposición",
            "duration_days": "Duración (días)",
            "uses": "Usos",
            "stackable": "Acumulable",
            "product_type": "Tipo de producto",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control"}),
            "price": forms.NumberInput(attrs={"class": "form-control"}),
            "duration_days": forms.NumberInput(attrs={"class": "form-control"}),
            "uses": forms.NumberInput(attrs={"class": "form-control"}),
            "product_type": forms.Select(attrs={"class": "form-select"}),
        }

    def save(self, commit=True):
        product = super().save(commit=False)
        if self.store is not None:
            product.store = self.store

        if commit:
            product.save()
            self.save_m2m()
            stock = self.cleaned_data["stock"]
            if stock is None and product.base_stock is not None:
                stock = product.base_stock
            shopkeeper_enabled = self.cleaned_data.get("available", False)
            WarehouseItem.objects.create(
                store=product.store,
                product=product,
                stock=stock,
                available=shopkeeper_enabled and (stock is None or stock > 0),
                shopkeeper_enabled=shopkeeper_enabled,
            )
        return product


class ProductUpdateForm(forms.ModelForm):
    base_stock = forms.IntegerField(
        label="Stock de reposición",
        required=False,
        min_value=1,
        help_text="Cantidad que repondrá el mantenimiento.",
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    stock = forms.IntegerField(
        label="Stock actual",
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    available = forms.BooleanField(
        label="Permitir ventas después de reponer",
        required=False,
        help_text="Desmárcalo para mantener el producto no disponible tras la reposición.",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    stackable = forms.BooleanField(
        label="Acumulable",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    class Meta:
        model = Product
        fields = [
            "name",
            "description",
            "price",
            "base_stock",
            "duration_days",
            "uses",
            "stackable",
            "product_type",
        ]
        labels = {
            "name": "Nombre del producto",
            "description": "Descripción",
            "price": "Precio",
            "base_stock": "Stock de reposición",
            "duration_days": "Duración (días)",
            "uses": "Usos",
            "stackable": "Acumulable",
            "product_type": "Tipo de producto",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control"}),
            "price": forms.NumberInput(attrs={"class": "form-control"}),
            "duration_days": forms.NumberInput(attrs={"class": "form-control"}),
            "uses": forms.NumberInput(attrs={"class": "form-control"}),
            "product_type": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        product = self.instance
        default_base_stock = Product.default_base_stock_for_store(product.store)
        if default_base_stock is not None:
            self.fields["base_stock"].required = True
        if product.base_stock is not None or default_base_stock is not None:
            self.fields["stock"].required = True
        if product and hasattr(product, "warehouse_item"):
            warehouse = product.warehouse_item
            if warehouse:  # si existe
                self.fields["stock"].initial = (
                    warehouse.stock
                    if warehouse.stock is not None
                    else product.base_stock or default_base_stock
                )
                self.fields["available"].initial = warehouse.shopkeeper_enabled

    def clean(self):
        cleaned_data = super().clean()
        if (
            cleaned_data.get("base_stock") is not None
            and cleaned_data.get("stock") is None
        ):
            cleaned_data["stock"] = cleaned_data["base_stock"]
        return cleaned_data

    def save(self, commit=True):
        product = super().save(commit=commit)
        if commit and hasattr(product, "warehouse_item"):
            warehouse = product.warehouse_item
            if warehouse:
                warehouse.stock = self.cleaned_data["stock"]
                warehouse.shopkeeper_enabled = self.cleaned_data["available"]
                warehouse.available = (
                    warehouse.shopkeeper_enabled
                    and (warehouse.stock is None or warehouse.stock > 0)
                )
                warehouse.save()
        return product
