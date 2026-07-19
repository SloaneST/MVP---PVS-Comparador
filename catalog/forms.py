from django import forms
from django.core.exceptions import ValidationError

from .models import Product, Supplier, SupplierOffer


class ProductComparisonForm(forms.Form):
    product = forms.ModelChoiceField(
        queryset=Product.objects.none(),
        label="Producto",
        empty_label="Seleccioná un producto",
        widget=forms.Select(
            attrs={
                "class": "form-control",
            }
        ),
    )

    quantity = forms.IntegerField(
        label="Cantidad",
        min_value=1,
        initial=1,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "min": 1,
            }
        ),
    )

    def __init__(
        self,
        *args,
        business=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        products = Product.objects.none()

        if business is not None:
            products = Product.objects.filter(
                business=business,
                is_active=True,
            )

        self.fields["product"].queryset = products.order_by(
            "brand",
            "name",
        )


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier

        fields = [
            "name",
            "contact_name",
            "phone",
            "email",
            "address",
            "website",
            "notes",
            "fixed_shipping_cost",
            "shipping_cost_per_kg",
            "minimum_purchase",
            "free_shipping_from",
            "is_active",
        ]

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ejemplo: Distribuidora Norte",
                }
            ),
            "fixed_shipping_cost": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                    "step": "0.01",
                }
            ),
            "shipping_cost_per_kg": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                    "step": "0.01",
                }
            ),
            "minimum_purchase": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                    "step": "0.01",
                }
            ),
            "free_shipping_from": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                    "step": "0.01",
                    "placeholder": "Dejar vacío si no corresponde",
                }
            ),
            "is_active": forms.CheckboxInput(
                attrs={
                    "class": "checkbox-input",
                }
            ),
                        "contact_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Nombre de la persona responsable",
                }
            ),

            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ejemplo: +54 11 1234-5678",
                }
            ),

            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ejemplo: ventas@proveedor.com",
                }
            ),

            "address": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Dirección o zona de distribución",
                }
            ),

            "website": forms.URLInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "https://...",
                }
            ),

            "notes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": (
                        "Horarios, condiciones especiales, "
                        "formas de pago u otras observaciones"
                    ),
                }
            ),
        }

    def __init__(
        self,
        *args,
        business=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.business = business

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if self.business is None:
            return name

        existing_suppliers = Supplier.objects.filter(
            business=self.business,
            name__iexact=name,
        )

        if self.instance.pk:
            existing_suppliers = existing_suppliers.exclude(
                pk=self.instance.pk
            )

        if existing_suppliers.exists():
            raise ValidationError(
                "Ya existe un proveedor con este nombre."
            )

        return name
    
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product

        fields = [
            "barcode",
            "name",
            "brand",
            "category",
            "presentation",
            "shipping_weight_kg",
            "is_active",
        ]

        widgets = {
            "barcode": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ejemplo: 7790000000001",
                }
            ),
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ejemplo: Leche entera",
                }
            ),
            "brand": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ejemplo: La Serenísima",
                }
            ),
            "category": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ejemplo: Lácteos",
                }
            ),
            "presentation": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ejemplo: Botella de 1 litro",
                }
            ),
            "shipping_weight_kg": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0.001",
                    "step": "0.001",
                    "placeholder": "Ejemplo: 1.000",
                }
            ),
            "is_active": forms.CheckboxInput(
                attrs={
                    "class": "checkbox-input",
                }
            ),
        }

    def __init__(
        self,
        *args,
        business=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.business = business

    def clean_barcode(self):
        barcode = (
            self.cleaned_data.get("barcode")
            or ""
        ).strip()

        if not barcode or self.business is None:
            return barcode

        existing_products = Product.objects.filter(
            business=self.business,
            barcode=barcode,
        )

        if self.instance.pk:
            existing_products = existing_products.exclude(
                pk=self.instance.pk
            )

        if existing_products.exists():
            raise ValidationError(
                "Ya existe un producto con este código de barras."
            )

        return barcode

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean_brand(self):
        return self.cleaned_data["brand"].strip()

    def clean_category(self):
        return self.cleaned_data["category"].strip()

    def clean_presentation(self):
        return self.cleaned_data["presentation"].strip()
    
class SupplierOfferForm(forms.ModelForm):
    class Meta:
        model = SupplierOffer

        fields = [
            "supplier",
            "product",
            "unit_price",
            "minimum_quantity",
            "available",
        ]

        widgets = {
            "supplier": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),
            "product": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),
            "unit_price": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0.01",
                    "step": "0.01",
                    "placeholder": "Ejemplo: 1250.00",
                }
            ),
            "minimum_quantity": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "1",
                    "step": "1",
                }
            ),
            "available": forms.CheckboxInput(
                attrs={
                    "class": "checkbox-input",
                }
            ),
        }

    def __init__(
        self,
        *args,
        business=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.business = business

        suppliers = Supplier.objects.none()
        products = Product.objects.none()

        if business is not None:
            suppliers = Supplier.objects.filter(
                business=business,
            ).order_by(
                "name",
            )

            products = Product.objects.filter(
                business=business,
            ).order_by(
                "brand",
                "name",
            )

        self.fields["supplier"].queryset = suppliers
        self.fields["product"].queryset = products

        self.fields["supplier"].empty_label = (
            "Seleccioná un proveedor"
        )

        self.fields["product"].empty_label = (
            "Seleccioná un producto"
        )

    def clean(self):
        cleaned_data = super().clean()

        supplier = cleaned_data.get("supplier")
        product = cleaned_data.get("product")

        if supplier is None or product is None:
            return cleaned_data

        if self.business is not None:
            if supplier.business_id != self.business.id:
                raise ValidationError(
                    "El proveedor no pertenece a tu comercio."
                )

            if product.business_id != self.business.id:
                raise ValidationError(
                    "El producto no pertenece a tu comercio."
                )

        existing_offers = SupplierOffer.objects.filter(
            supplier=supplier,
            product=product,
        )

        if self.instance.pk:
            existing_offers = existing_offers.exclude(
                pk=self.instance.pk
            )

        if existing_offers.exists():
            raise ValidationError(
                "Ya existe una oferta de este proveedor "
                "para el producto seleccionado."
            )

        return cleaned_data