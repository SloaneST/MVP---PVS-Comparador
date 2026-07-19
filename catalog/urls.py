from django.urls import path

from . import views


app_name = "catalog"

urlpatterns = [
    path(
        "",
        views.home,
        name="home",
    ),
    path(
        "comparar/",
        views.compare_products,
        name="compare",
    ),
    path(
        "proveedores/",
        views.supplier_list,
        name="supplier_list",
    ),
    path(
        "proveedores/nuevo/",
        views.supplier_create,
        name="supplier_create",
    ),

    path(
    "proveedores/<int:pk>/",
    views.supplier_detail,
    name="supplier_detail",
    ),

    path(
        "proveedores/<int:pk>/editar/",
        views.supplier_update,
        name="supplier_update",
    ),
    path(
        "proveedores/<int:pk>/cambiar-estado/",
        views.supplier_toggle_active,
        name="supplier_toggle_active",
    ),
    path(
        "proveedores/<int:pk>/eliminar/",
        views.supplier_delete,
        name="supplier_delete",
    ),
    path(
        "productos/",
        views.product_list,
        name="product_list",
    ),
    path(
        "productos/nuevo/",
        views.product_create,
        name="product_create",
    ),
    path(
        "productos/<int:pk>/editar/",
        views.product_update,
        name="product_update",
    ),
    path(
        "productos/<int:pk>/cambiar-estado/",
        views.product_toggle_active,
        name="product_toggle_active",
    ),

    path(
        "ofertas/",
        views.offer_list,
        name="offer_list",
    ),
    path(
        "ofertas/nueva/",
        views.offer_create,
        name="offer_create",
    ),
    path(
        "ofertas/<int:pk>/editar/",
        views.offer_update,
        name="offer_update",
    ),
    path(
        "ofertas/<int:pk>/cambiar-disponibilidad/",
        views.offer_toggle_available,
        name="offer_toggle_available",
    ),
]