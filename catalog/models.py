from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Business(models.Model):
    """
    Comercio administrado por el usuario.

    En el MVP, cada usuario puede tener un único comercio.
    """

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="business",
        verbose_name="propietario",
    )
    name = models.CharField(
        max_length=150,
        verbose_name="nombre",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="fecha de creación",
    )

    class Meta:
        verbose_name = "comercio"
        verbose_name_plural = "comercios"

    def __str__(self):
        return self.name


class Supplier(models.Model):
    """
    Proveedor registrado por un comercio.
    """

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="suppliers",
        verbose_name="comercio",
    )
    name = models.CharField(
        max_length=150,
        verbose_name="nombre",
    )
    
    contact_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="persona de contacto",
    )

    phone = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="teléfono",
    )

    email = models.EmailField(
        blank=True,
        verbose_name="correo electrónico",
    )

    address = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="dirección",
    )

    website = models.URLField(
        blank=True,
        verbose_name="sitio web",
    )

    notes = models.TextField(
        blank=True,
        verbose_name="notas",
    )

    fixed_shipping_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="costo fijo de envío",
    )
    shipping_cost_per_kg = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="costo de envío por kilogramo",
    )
    minimum_purchase = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="compra mínima",
    )
    free_shipping_from = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="envío gratuito desde",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="activo",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="fecha de creación",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="última modificación",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "proveedor"
        verbose_name_plural = "proveedores"
        constraints = [
            models.UniqueConstraint(
                fields=["business", "name"],
                name="unique_supplier_name_per_business",
            ),
        ]

    def __str__(self):
        return self.name


class Product(models.Model):
    """
    Producto que el comercio desea comparar entre proveedores.
    """

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="products",
        verbose_name="comercio",
    )
    barcode = models.CharField(
        max_length=50,
        blank=True,
        default="",
        verbose_name="código de barras",
    )
    name = models.CharField(
        max_length=200,
        verbose_name="nombre",
    )
    brand = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="marca",
    )
    category = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="categoría",
    )
    presentation = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="presentación",
        help_text="Ejemplo: botella de 1 litro, paquete de 500 gramos.",
    )
    shipping_weight_kg = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
        verbose_name="peso para envío en kg",
        help_text="Debe incluir el peso aproximado del producto y su envase.",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="activo",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="fecha de creación",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="última modificación",
    )

    class Meta:
        ordering = ["brand", "name"]
        verbose_name = "producto"
        verbose_name_plural = "productos"
        constraints = [
            models.UniqueConstraint(
                fields=["business", "barcode"],
                condition=~Q(barcode=""),
                name="unique_nonempty_barcode_per_business",
            ),
        ]

    def __str__(self):
        parts = [self.name]

        if self.brand:
            parts.append(self.brand)

        if self.presentation:
            parts.append(self.presentation)

        return " - ".join(parts)


class SupplierOffer(models.Model):
    """
    Precio al que un proveedor ofrece un determinado producto.
    """

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name="offers",
        verbose_name="proveedor",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="offers",
        verbose_name="producto",
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="precio unitario",
    )
    minimum_quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name="cantidad mínima",
    )
    available = models.BooleanField(
        default=True,
        verbose_name="disponible",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="última actualización",
    )

    class Meta:
        ordering = ["unit_price"]
        verbose_name = "oferta de proveedor"
        verbose_name_plural = "ofertas de proveedores"
        constraints = [
            models.UniqueConstraint(
                fields=["supplier", "product"],
                name="unique_supplier_product_offer",
            ),
        ]

    def clean(self):
        """
        Impide asociar una oferta a un proveedor y un producto
        pertenecientes a comercios diferentes.
        """

        super().clean()

        if not self.supplier_id or not self.product_id:
            return

        if self.supplier.business_id != self.product.business_id:
            raise ValidationError(
                "El proveedor y el producto deben pertenecer al mismo comercio."
            )

    def shipping_cost_per_unit(self):
        return (
            self.product.shipping_weight_kg
            * self.supplier.shipping_cost_per_kg
        )

    def effective_unit_cost(self):
        return self.unit_price + self.shipping_cost_per_unit()

    def __str__(self):
        return f"{self.product} — {self.supplier}"