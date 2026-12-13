from django.shortcuts import get_object_or_404, redirect, render
from apps.users.models import CustomUser
from apps.stores.models import Store, Product, WarehouseItem, InventoryItem
from apps.bank.models import BankAccount, Loan, Transaction
from apps.utils.models import PurchaseReceipt, GiftReceipt, UsageReceipt
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import user_passes_test
from django.utils import timezone
from .banker_services import bulk_add, update_account
from django.contrib.auth.decorators import login_required
from .forms import StoreUpdateForm, ProductCreationForm, ProductUpdateForm
from .shop_services import grant_product
from django.db import transaction as db_transaction
from apps.maintenance import maintenance

# SHOPKEEPER DASHBOARD


def is_shopkeeper(user):
    return user.is_authenticated and user.role == "shopkeeper"


@user_passes_test(is_shopkeeper)
def shop_dashboard_view(request):
    stores = Store.objects.all()
    users = CustomUser.objects.filter(role='student')

    context = {"stores": stores, "users": users}

    return render(request, "shopkeeper/shop_dashboard.html", context)


@user_passes_test(is_shopkeeper)
def update_expires_view(request):
    if request.method == "POST":
        maintenance.run_maintenance()
        messages.success(request, "Expiraciones y mantenimiento actualizados.")

    return redirect("shopkeeper_dashboard")


# Dashboard options

@user_passes_test(is_shopkeeper)
def update_store_view(request, pk):
    store = get_object_or_404(Store, pk=pk)
    
    if request.method == "POST":
        form = StoreUpdateForm(request.POST, instance=store)

        if form.is_valid():
            with db_transaction.atomic():
                form.save()
                messages.success(request, "Tienda actualizada correctamente.")
                return redirect("shopkeeper_dashboard")

    else:
        form = StoreUpdateForm(instance=store)

    return render(request, "shopkeeper/forms/store_form.html", {"form": form})


@user_passes_test(is_shopkeeper)
def create_product_view(request, store_id):
    store = get_object_or_404(Store, pk=store_id)
    if request.method == "POST":
        form = ProductCreationForm(request.POST, store=store)

        if form.is_valid():
            with db_transaction.atomic():
                form.save()

                messages.success(request, "Producto creado correctamente.")
                return redirect("shopkeeper_dashboard")

    else:
        form = ProductCreationForm(store=store)

    return render(request, "shopkeeper/forms/product_form.html", {"form": form, "store": store})


@login_required(login_url='/users/login/')
def update_product_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductUpdateForm(request.POST, instance=product)

        if form.is_valid():
            with db_transaction.atomic():
                form.save()

                messages.success(request, "Producto actualizado correctamente.")
                return redirect("shopkeeper_dashboard")

    else:
        form = ProductUpdateForm(instance=product)

    return render(request, "shopkeeper/forms/product_form.html", {"form": form, "product": product})


@user_passes_test(is_shopkeeper)
def grant_product_view(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        user_id = request.POST.get("user_id")
        user = get_object_or_404(CustomUser, pk=user_id)
        grant_product(request, user, product)
        messages.success(
            request, f"Producto {product.name} otorgado a {user.username}.")

    return redirect("shopkeeper_dashboard")


# Receipts lists

@user_passes_test(is_shopkeeper)
def purchase_gift_list_view(request):
    purchases = PurchaseReceipt.objects.select_related("user", "product").order_by("-created_at")
    gifts = GiftReceipt.objects.select_related("user", "product").order_by("-created_at")

    return render(request, "shopkeeper/purchase_gift_list.html", {
        "purchases": purchases,
        "gifts": gifts
    })


@user_passes_test(is_shopkeeper)
def usage_list_view(request):
    receipts = UsageReceipt.objects.select_related("user", "product").order_by("-created_at")

    return render(request, "shopkeeper/usage_list.html", {
        "receipts": receipts
    })


@user_passes_test(is_shopkeeper)
def discount_view(request, store_id):
    store = get_object_or_404(Store, id=store_id)
    discount = store.discount 
    discount = int(discount * 100) if discount else None
    
    if request.method == 'POST':
        with db_transaction.atomic():
            if 'remove_discount' in request.POST:
                store.discount = None
            
            else:
                discount = int(request.POST.get('discount'))
                store.discount = (discount / 100) if discount else None
                
            store.save()
            return redirect("shopkeeper_dashboard")
    
    context = {
        'store': store,
        'discount': discount,
    }

    return render(request, "shopkeeper/discount.html", context)
