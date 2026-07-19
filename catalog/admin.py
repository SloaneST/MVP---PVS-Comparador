from django.contrib import admin

from .models import Business, Product, Supplier, SupplierOffer


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "created_at")
    search_fields = ("name", "owner__username")


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "business",
        "shipping_cost_per_kg",
        "minimum_purchase",
        "is_active",
    )
    list_filter = ("is_active", "business")
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "brand",
        "presentation",
        "barcode",
        "shipping_weight_kg",
        "is_active",
    )
    list_filter = ("is_active", "category", "brand")
    search_fields = ("name", "brand", "barcode")


@admin.register(SupplierOffer)
class SupplierOfferAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "supplier",
        "unit_price",
        "minimum_quantity",
        "available",
        "updated_at",
    )
    list_filter = ("available", "supplier")
    search_fields = (
        "product__name",
        "product__brand",
        "product__barcode",
        "supplier__name",
        "name",
        "contact_name",
        "phone",
        "email",
    )
    autocomplete_fields = ("product", "supplier")