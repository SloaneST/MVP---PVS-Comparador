"""Pruebas automatizadas de la aplicación catalog.

El archivo está organizado por áreas funcionales:

1. Utilidades compartidas.
2. Servicio de comparación.
3. Gestión de proveedores.
4. Gestión de productos.
5. Gestión de ofertas.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Business, Product, Supplier, SupplierOffer
from .services import compare_product_offers


# ==================================================
# 1. UTILIDADES COMPARTIDAS
# ==================================================


class AuthenticatedBusinessTestCase(TestCase):
    """Base para pruebas que necesitan dos comercios y un usuario autenticado."""

    password = "ContraseñaSegura123!"

    @classmethod
    def create_user_with_business(cls, *, username, business_name):
        user_model = get_user_model()

        user = user_model.objects.create_user(
            username=username,
            password=cls.password,
        )

        business = Business.objects.create(
            owner=user,
            name=business_name,
        )

        return user, business

    def setUp(self):
        """Inicia sesión con el usuario principal antes de cada prueba."""

        self.client.login(
            username=self.user_a.username,
            password=self.password,
        )


# ==================================================
# 2. SERVICIO DE COMPARACIÓN
# ==================================================


class CompareProductOffersTests(TestCase):
    """Pruebas del servicio que compara ofertas de un producto."""

    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()

        cls.user = user_model.objects.create_user(
            username="comerciante",
            password="contraseña-segura",
        )

        cls.business = Business.objects.create(
            owner=cls.user,
            name="Almacén de pruebas",
        )

        cls.product = Product.objects.create(
            business=cls.business,
            barcode="7790000000001",
            name="Leche entera",
            brand="La Serenísima",
            category="Lácteos",
            presentation="Botella de 1 litro",
            shipping_weight_kg=Decimal("1.000"),
        )

    def create_offer(
        self,
        *,
        supplier_name,
        unit_price,
        fixed_shipping_cost="0.00",
        shipping_cost_per_kg="0.00",
        minimum_purchase="0.00",
        free_shipping_from=None,
        minimum_quantity=1,
        available=True,
        supplier_active=True,
    ):
        """Crea un proveedor y su oferta para reducir código repetido."""

        free_shipping_value = (
            None
            if free_shipping_from is None
            else Decimal(str(free_shipping_from))
        )

        supplier = Supplier.objects.create(
            business=self.business,
            name=supplier_name,
            fixed_shipping_cost=Decimal(str(fixed_shipping_cost)),
            shipping_cost_per_kg=Decimal(str(shipping_cost_per_kg)),
            minimum_purchase=Decimal(str(minimum_purchase)),
            free_shipping_from=free_shipping_value,
            is_active=supplier_active,
        )

        return SupplierOffer.objects.create(
            supplier=supplier,
            product=self.product,
            unit_price=Decimal(str(unit_price)),
            minimum_quantity=minimum_quantity,
            available=available,
        )

    # --------------------------------------------------
    # Cálculos de costos
    # --------------------------------------------------

    def test_calculates_price_weight_shipping_and_total(self):
        self.create_offer(
            supplier_name="Distribuidora Norte",
            unit_price="1250.00",
            shipping_cost_per_kg="80.00",
        )

        comparison = compare_product_offers(
            product=self.product,
            quantity=12,
        )

        self.assertEqual(len(comparison["eligible"]), 1)

        result = comparison["eligible"][0]

        self.assertEqual(result["product_subtotal"], Decimal("15000.00"))
        self.assertEqual(result["total_weight"], Decimal("12.000"))
        self.assertEqual(result["shipping_cost"], Decimal("960.00"))
        self.assertEqual(result["total_cost"], Decimal("15960.00"))
        self.assertEqual(result["effective_unit_cost"], Decimal("1330.00"))

    def test_applies_fixed_and_weight_based_shipping(self):
        self.create_offer(
            supplier_name="Proveedor con envío fijo",
            unit_price="100.00",
            fixed_shipping_cost="500.00",
            shipping_cost_per_kg="20.00",
        )

        comparison = compare_product_offers(
            product=self.product,
            quantity=3,
        )

        result = comparison["eligible"][0]

        # $500 fijos + 3 kg × $20.
        self.assertEqual(result["shipping_cost"], Decimal("560.00"))

        # $300 en productos + $560 de envío.
        self.assertEqual(result["total_cost"], Decimal("860.00"))

    def test_applies_free_shipping_threshold(self):
        self.create_offer(
            supplier_name="Proveedor con envío gratuito",
            unit_price="600.00",
            fixed_shipping_cost="500.00",
            shipping_cost_per_kg="20.00",
            free_shipping_from="1000.00",
        )

        comparison = compare_product_offers(
            product=self.product,
            quantity=2,
        )

        result = comparison["eligible"][0]

        self.assertTrue(result["has_free_shipping"])
        self.assertEqual(result["shipping_cost"], Decimal("0.00"))
        self.assertEqual(result["total_cost"], Decimal("1200.00"))

    # --------------------------------------------------
    # Exclusiones
    # --------------------------------------------------

    def test_excludes_offer_below_minimum_quantity(self):
        offer = self.create_offer(
            supplier_name="Mayorista por caja",
            unit_price="900.00",
            minimum_quantity=6,
        )

        comparison = compare_product_offers(
            product=self.product,
            quantity=5,
        )

        self.assertEqual(comparison["eligible"], [])
        self.assertEqual(len(comparison["excluded"]), 1)
        self.assertEqual(comparison["excluded"][0]["offer"], offer)
        self.assertIn(
            "cantidad mínima",
            comparison["excluded"][0]["reason"],
        )

    def test_excludes_offer_below_supplier_minimum_purchase(self):
        offer = self.create_offer(
            supplier_name="Proveedor con compra mínima",
            unit_price="300.00",
            minimum_purchase="1000.00",
        )

        comparison = compare_product_offers(
            product=self.product,
            quantity=3,
        )

        self.assertEqual(comparison["eligible"], [])
        self.assertEqual(comparison["excluded"][0]["offer"], offer)
        self.assertIn(
            "compra mínima",
            comparison["excluded"][0]["reason"],
        )

    def test_ignores_unavailable_and_inactive_offers(self):
        self.create_offer(
            supplier_name="Proveedor válido",
            unit_price="1000.00",
        )

        self.create_offer(
            supplier_name="Oferta sin disponibilidad",
            unit_price="800.00",
            available=False,
        )

        self.create_offer(
            supplier_name="Proveedor inactivo",
            unit_price="700.00",
            supplier_active=False,
        )

        comparison = compare_product_offers(
            product=self.product,
            quantity=1,
        )

        supplier_names = [
            result["supplier"].name
            for result in comparison["eligible"]
        ]

        self.assertEqual(supplier_names, ["Proveedor válido"])

    # --------------------------------------------------
    # Orden y resultados vacíos
    # --------------------------------------------------

    def test_sorts_results_and_marks_all_tied_best_offers(self):
        self.create_offer(
            supplier_name="Distribuidora Norte",
            unit_price="1250.00",
            shipping_cost_per_kg="80.00",
        )

        self.create_offer(
            supplier_name="Proveedor Sur",
            unit_price="1290.00",
            shipping_cost_per_kg="40.00",
        )

        self.create_offer(
            supplier_name="Mayorista Central",
            unit_price="1210.00",
            shipping_cost_per_kg="150.00",
        )

        comparison = compare_product_offers(
            product=self.product,
            quantity=1,
        )

        totals = [
            result["total_cost"]
            for result in comparison["eligible"]
        ]

        self.assertEqual(
            totals,
            [
                Decimal("1330.00"),
                Decimal("1330.00"),
                Decimal("1360.00"),
            ],
        )

        self.assertEqual(comparison["best_count"], 2)
        self.assertTrue(comparison["eligible"][0]["is_best"])
        self.assertTrue(comparison["eligible"][1]["is_best"])
        self.assertFalse(comparison["eligible"][2]["is_best"])

    def test_returns_empty_results_when_product_has_no_offers(self):
        comparison = compare_product_offers(
            product=self.product,
            quantity=1,
        )

        self.assertEqual(comparison["eligible"], [])
        self.assertEqual(comparison["excluded"], [])
        self.assertEqual(comparison["best_count"], 0)


# ==================================================
# 3. GESTIÓN DE PROVEEDORES
# ==================================================


class SupplierManagementTests(AuthenticatedBusinessTestCase):
    """Pruebas de listado, detalle, edición, estado y eliminación."""

    @classmethod
    def setUpTestData(cls):
        cls.user_a, cls.business_a = cls.create_user_with_business(
            username="comerciante_a",
            business_name="Comercio A",
        )

        cls.supplier_a = Supplier.objects.create(
            business=cls.business_a,
            name="Proveedor del comercio A",
        )

        cls.user_b, cls.business_b = cls.create_user_with_business(
            username="comerciante_b",
            business_name="Comercio B",
        )

        cls.supplier_b = Supplier.objects.create(
            business=cls.business_b,
            name="Proveedor del comercio B",
        )

    # --------------------------------------------------
    # Listado y aislamiento entre comercios
    # --------------------------------------------------

    def test_supplier_list_only_shows_current_business(self):
        response = self.client.get(
            reverse("catalog:supplier_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.supplier_a.name)
        self.assertNotContains(response, self.supplier_b.name)

    def test_cannot_edit_supplier_from_another_business(self):
        response = self.client.get(
            reverse(
                "catalog:supplier_update",
                args=[self.supplier_b.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_cannot_view_supplier_from_another_business(self):
        response = self.client.get(
            reverse(
                "catalog:supplier_detail",
                args=[self.supplier_b.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # Creación y ficha individual
    # --------------------------------------------------

    def test_create_supplier_assigns_current_business(self):
        response = self.client.post(
            reverse("catalog:supplier_create"),
            {
                "name": "Proveedor nuevo",
                "contact_name": "Ana Gómez",
                "phone": "+54 11 5555-1234",
                "email": "ventas@proveedornuevo.com",
                "address": "Buenos Aires",
                "website": "https://proveedornuevo.com",
                "notes": "Entrega los días martes.",
                "fixed_shipping_cost": "100.00",
                "shipping_cost_per_kg": "25.00",
                "minimum_purchase": "500.00",
                "free_shipping_from": "",
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 302)

        supplier = Supplier.objects.get(
            business=self.business_a,
            name="Proveedor nuevo",
        )

        self.assertEqual(supplier.business, self.business_a)
        self.assertEqual(supplier.contact_name, "Ana Gómez")
        self.assertEqual(supplier.email, "ventas@proveedornuevo.com")

    def test_supplier_detail_shows_contact_information_and_own_offers(self):
        self.supplier_a.contact_name = "María Pérez"
        self.supplier_a.phone = "+54 11 1234-5678"
        self.supplier_a.email = "ventas@proveedor.com"
        self.supplier_a.save(
            update_fields=[
                "contact_name",
                "phone",
                "email",
            ]
        )

        product = Product.objects.create(
            business=self.business_a,
            name="Producto del proveedor",
            shipping_weight_kg=Decimal("1.000"),
        )

        SupplierOffer.objects.create(
            supplier=self.supplier_a,
            product=product,
            unit_price=Decimal("1250.00"),
            available=False,
        )

        other_supplier = Supplier.objects.create(
            business=self.business_a,
            name="Otro proveedor",
        )

        other_product = Product.objects.create(
            business=self.business_a,
            name="Producto de otro proveedor",
            shipping_weight_kg=Decimal("0.500"),
        )

        SupplierOffer.objects.create(
            supplier=other_supplier,
            product=other_product,
            unit_price=Decimal("900.00"),
        )

        response = self.client.get(
            reverse(
                "catalog:supplier_detail",
                args=[self.supplier_a.pk],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "María Pérez")
        self.assertContains(response, "+54 11 1234-5678")
        self.assertContains(response, "ventas@proveedor.com")
        self.assertContains(response, product.name)

        # La ficha debe mostrar incluso ofertas no disponibles.
        self.assertContains(response, "No disponible")

        # No debe mezclar ofertas pertenecientes a otros proveedores.
        self.assertNotContains(response, other_product.name)

    # --------------------------------------------------
    # Activación y desactivación
    # --------------------------------------------------

    def test_can_toggle_own_supplier_status(self):
        response = self.client.post(
            reverse(
                "catalog:supplier_toggle_active",
                args=[self.supplier_a.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        self.supplier_a.refresh_from_db()
        self.assertFalse(self.supplier_a.is_active)

    # --------------------------------------------------
    # Confirmación y eliminación en cascada
    # --------------------------------------------------

    def test_delete_confirmation_page_warns_about_associated_offers(self):
        product = Product.objects.create(
            business=self.business_a,
            name="Producto con oferta",
            shipping_weight_kg=Decimal("1.000"),
        )

        SupplierOffer.objects.create(
            supplier=self.supplier_a,
            product=product,
            unit_price=Decimal("1000.00"),
        )

        response = self.client.get(
            reverse(
                "catalog:supplier_delete",
                args=[self.supplier_a.pk],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "1 oferta(s) asociada(s)")
        self.assertContains(response, self.supplier_a.name)

    def test_can_delete_supplier_without_offers(self):
        supplier = Supplier.objects.create(
            business=self.business_a,
            name="Proveedor eliminable",
        )

        response = self.client.post(
            reverse(
                "catalog:supplier_delete",
                args=[supplier.pk],
            ),
            {
                "confirmation_name": supplier.name,
                "confirm_delete": "on",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Supplier.objects.filter(pk=supplier.pk).exists()
        )

    def test_can_delete_supplier_with_associated_offers(self):
        product = Product.objects.create(
            business=self.business_a,
            name="Producto del proveedor",
            shipping_weight_kg=Decimal("1.000"),
        )

        offer = SupplierOffer.objects.create(
            supplier=self.supplier_a,
            product=product,
            unit_price=Decimal("1000.00"),
        )

        response = self.client.post(
            reverse(
                "catalog:supplier_delete",
                args=[self.supplier_a.pk],
            ),
            {
                "confirmation_name": self.supplier_a.name,
                "confirm_delete": "on",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Supplier.objects.filter(pk=self.supplier_a.pk).exists()
        )
        self.assertFalse(
            SupplierOffer.objects.filter(pk=offer.pk).exists()
        )

        # El producto no depende del proveedor y debe conservarse.
        self.assertTrue(
            Product.objects.filter(pk=product.pk).exists()
        )

    def test_cannot_delete_supplier_with_wrong_confirmation_name(self):
        response = self.client.post(
            reverse(
                "catalog:supplier_delete",
                args=[self.supplier_a.pk],
            ),
            {
                "confirmation_name": "Nombre incorrecto",
                "confirm_delete": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "El nombre ingresado no coincide",
        )
        self.assertTrue(
            Supplier.objects.filter(pk=self.supplier_a.pk).exists()
        )

    def test_cannot_delete_supplier_without_accepting_warning(self):
        response = self.client.post(
            reverse(
                "catalog:supplier_delete",
                args=[self.supplier_a.pk],
            ),
            {
                "confirmation_name": self.supplier_a.name,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Debés aceptar",
        )
        self.assertTrue(
            Supplier.objects.filter(pk=self.supplier_a.pk).exists()
        )

    def test_cannot_delete_supplier_from_another_business(self):
        response = self.client.post(
            reverse(
                "catalog:supplier_delete",
                args=[self.supplier_b.pk],
            ),
            {
                "confirmation_name": self.supplier_b.name,
                "confirm_delete": "on",
            },
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Supplier.objects.filter(pk=self.supplier_b.pk).exists()
        )

    def test_supplier_detail_contains_delete_link(self):
        response = self.client.get(
            reverse(
                "catalog:supplier_detail",
                args=[self.supplier_a.pk],
            )
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        delete_url = reverse(
            "catalog:supplier_delete",
            args=[self.supplier_a.pk],
        )

        self.assertContains(
            response,
            delete_url,
        )

        self.assertContains(
            response,
            "Eliminar proveedor",
        )


# ==================================================
# 4. GESTIÓN DE PRODUCTOS
# ==================================================


class ProductManagementTests(AuthenticatedBusinessTestCase):
    """Pruebas de listado, creación, edición y estado de productos."""

    @classmethod
    def setUpTestData(cls):
        cls.user_a, cls.business_a = cls.create_user_with_business(
            username="productos_a",
            business_name="Comercio de productos A",
        )

        cls.product_a = Product.objects.create(
            business=cls.business_a,
            barcode="7791111111111",
            name="Producto del comercio A",
            brand="Marca A",
            category="Categoría A",
            presentation="Paquete",
            shipping_weight_kg=Decimal("1.000"),
        )

        cls.user_b, cls.business_b = cls.create_user_with_business(
            username="productos_b",
            business_name="Comercio de productos B",
        )

        cls.product_b = Product.objects.create(
            business=cls.business_b,
            barcode="7792222222222",
            name="Producto del comercio B",
            brand="Marca B",
            category="Categoría B",
            presentation="Botella",
            shipping_weight_kg=Decimal("2.000"),
        )

    def test_product_list_only_shows_current_business(self):
        response = self.client.get(
            reverse("catalog:product_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product_a.name)
        self.assertNotContains(response, self.product_b.name)

    def test_create_product_assigns_current_business(self):
        response = self.client.post(
            reverse("catalog:product_create"),
            {
                "barcode": "7793333333333",
                "name": "Producto nuevo",
                "brand": "Marca nueva",
                "category": "Almacén",
                "presentation": "Paquete de 500 gramos",
                "shipping_weight_kg": "0.500",
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 302)

        product = Product.objects.get(
            barcode="7793333333333"
        )

        self.assertEqual(product.business, self.business_a)

    def test_cannot_edit_product_from_another_business(self):
        response = self.client.get(
            reverse(
                "catalog:product_update",
                args=[self.product_b.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_can_toggle_own_product_status(self):
        response = self.client.post(
            reverse(
                "catalog:product_toggle_active",
                args=[self.product_a.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        self.product_a.refresh_from_db()
        self.assertFalse(self.product_a.is_active)

    def test_rejects_duplicate_barcode_in_same_business(self):
        response = self.client.post(
            reverse("catalog:product_create"),
            {
                "barcode": self.product_a.barcode,
                "name": "Producto duplicado",
                "brand": "Otra marca",
                "category": "Otra categoría",
                "presentation": "Otra presentación",
                "shipping_weight_kg": "1.000",
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Ya existe un producto con este código de barras.",
        )
        self.assertEqual(
            Product.objects.filter(
                business=self.business_a,
                barcode=self.product_a.barcode,
            ).count(),
            1,
        )


# ==================================================
# 5. GESTIÓN DE OFERTAS
# ==================================================


class OfferManagementTests(AuthenticatedBusinessTestCase):
    """Pruebas de listado, creación, edición y disponibilidad de ofertas."""

    @classmethod
    def setUpTestData(cls):
        cls.user_a, cls.business_a = cls.create_user_with_business(
            username="ofertas_a",
            business_name="Comercio de ofertas A",
        )

        cls.supplier_a = Supplier.objects.create(
            business=cls.business_a,
            name="Proveedor A",
        )

        cls.product_a = Product.objects.create(
            business=cls.business_a,
            barcode="7794444444444",
            name="Producto A",
            brand="Marca A",
            shipping_weight_kg=Decimal("1.000"),
        )

        cls.offer_a = SupplierOffer.objects.create(
            supplier=cls.supplier_a,
            product=cls.product_a,
            unit_price=Decimal("1000.00"),
            minimum_quantity=1,
        )

        cls.user_b, cls.business_b = cls.create_user_with_business(
            username="ofertas_b",
            business_name="Comercio de ofertas B",
        )

        cls.supplier_b = Supplier.objects.create(
            business=cls.business_b,
            name="Proveedor B",
        )

        cls.product_b = Product.objects.create(
            business=cls.business_b,
            barcode="7795555555555",
            name="Producto B",
            brand="Marca B",
            shipping_weight_kg=Decimal("2.000"),
        )

        cls.offer_b = SupplierOffer.objects.create(
            supplier=cls.supplier_b,
            product=cls.product_b,
            unit_price=Decimal("2000.00"),
            minimum_quantity=2,
        )

    # --------------------------------------------------
    # Listado y aislamiento entre comercios
    # --------------------------------------------------

    def test_offer_list_only_shows_current_business(self):
        response = self.client.get(
            reverse("catalog:offer_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product_a.name)
        self.assertContains(response, self.supplier_a.name)
        self.assertNotContains(response, self.product_b.name)
        self.assertNotContains(response, self.supplier_b.name)

    def test_cannot_edit_offer_from_another_business(self):
        response = self.client.get(
            reverse(
                "catalog:offer_update",
                args=[self.offer_b.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # Creación y validaciones
    # --------------------------------------------------

    def test_create_offer_for_current_business(self):
        second_supplier = Supplier.objects.create(
            business=self.business_a,
            name="Segundo proveedor A",
        )

        response = self.client.post(
            reverse("catalog:offer_create"),
            {
                "supplier": second_supplier.pk,
                "product": self.product_a.pk,
                "unit_price": "950.00",
                "minimum_quantity": "3",
                "available": "on",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            SupplierOffer.objects.filter(
                supplier=second_supplier,
                product=self.product_a,
                unit_price=Decimal("950.00"),
            ).exists()
        )

    def test_offer_create_preselects_supplier_from_query_parameter(self):
        second_supplier = Supplier.objects.create(
            business=self.business_a,
            name="Proveedor preseleccionado",
        )

        response = self.client.get(
            reverse("catalog:offer_create"),
            {
                "supplier": second_supplier.pk,
            },
        )

        self.assertEqual(response.status_code, 200)

        initial_supplier = response.context["form"].initial.get(
            "supplier"
        )
        initial_supplier_pk = getattr(
            initial_supplier,
            "pk",
            initial_supplier,
        )

        self.assertEqual(
            initial_supplier_pk,
            second_supplier.pk,
        )

    def test_does_not_preselect_supplier_from_another_business(self):
        response = self.client.get(
            reverse("catalog:offer_create"),
            {
                "supplier": self.supplier_b.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(
            response.context["form"].initial.get("supplier")
        )

    def test_cannot_create_offer_with_foreign_product(self):
        response = self.client.post(
            reverse("catalog:offer_create"),
            {
                "supplier": self.supplier_a.pk,
                "product": self.product_b.pk,
                "unit_price": "500.00",
                "minimum_quantity": "1",
                "available": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            SupplierOffer.objects.filter(
                supplier=self.supplier_a,
                product=self.product_b,
            ).exists()
        )

    def test_cannot_create_offer_with_foreign_supplier(self):
        response = self.client.post(
            reverse("catalog:offer_create"),
            {
                "supplier": self.supplier_b.pk,
                "product": self.product_a.pk,
                "unit_price": "500.00",
                "minimum_quantity": "1",
                "available": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            SupplierOffer.objects.filter(
                supplier=self.supplier_b,
                product=self.product_a,
            ).exists()
        )

    def test_rejects_duplicate_supplier_product_offer(self):
        response = self.client.post(
            reverse("catalog:offer_create"),
            {
                "supplier": self.supplier_a.pk,
                "product": self.product_a.pk,
                "unit_price": "900.00",
                "minimum_quantity": "1",
                "available": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Ya existe una oferta de este proveedor",
        )
        self.assertEqual(
            SupplierOffer.objects.filter(
                supplier=self.supplier_a,
                product=self.product_a,
            ).count(),
            1,
        )

    # --------------------------------------------------
    # Disponibilidad
    # --------------------------------------------------

    def test_can_toggle_own_offer_availability(self):
        response = self.client.post(
            reverse(
                "catalog:offer_toggle_available",
                args=[self.offer_a.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        self.offer_a.refresh_from_db()
        self.assertFalse(self.offer_a.available)