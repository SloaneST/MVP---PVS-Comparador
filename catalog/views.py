from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ProductComparisonForm, SupplierForm, ProductForm, SupplierOfferForm
from .models import Business, Supplier, SupplierOffer, Product
from .services import compare_product_offers

from django.db.models import Count
from django.db import transaction


def get_user_business(user):
    """
    Devuelve el comercio asociado al usuario autenticado.
    """

    return Business.objects.filter(
        owner=user
    ).first()


@login_required
def home(request):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    context = {
        "business": business,
        "business_count": 1,
        "supplier_count": business.suppliers.count(),
        "product_count": business.products.count(),
        "offer_count": SupplierOffer.objects.filter(
            supplier__business=business,
            product__business=business,
        ).count(),
    }

    return render(
        request,
        "catalog/home.html",
        context,
    )


@login_required
def compare_products(request):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    form = ProductComparisonForm(
        request.GET or None,
        business=business,
    )

    comparison = None
    selected_product = None
    quantity = None

    if form.is_valid():
        selected_product = form.cleaned_data["product"]
        quantity = form.cleaned_data["quantity"]

        comparison = compare_product_offers(
            product=selected_product,
            quantity=quantity,
        )

    context = {
        "business": business,
        "form": form,
        "comparison": comparison,
        "selected_product": selected_product,
        "quantity": quantity,
    }

    return render(
        request,
        "catalog/compare.html",
        context,
    )


@login_required
def supplier_list(request):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    suppliers = (
        business.suppliers
        .annotate(
            offer_count=Count("offers")
        )
        .order_by("name")
    )

    context = {
        "business": business,
        "suppliers": suppliers,
    }

    return render(
        request,
        "catalog/supplier_list.html",
        context,
    )


@login_required
def supplier_create(request):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    form = SupplierForm(
        request.POST or None,
        business=business,
    )

    if request.method == "POST" and form.is_valid():
        supplier = form.save(commit=False)
        supplier.business = business
        supplier.save()

        messages.success(
            request,
            f'Se registró el proveedor "{supplier.name}".',
        )

        return redirect(
            "catalog:supplier_list"
        )

    context = {
        "business": business,
        "form": form,
        "page_title": "Registrar proveedor",
        "submit_label": "Guardar proveedor",
    }

    return render(
        request,
        "catalog/supplier_form.html",
        context,
    )


@login_required
def supplier_update(request, pk):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    supplier = get_object_or_404(
        Supplier,
        pk=pk,
        business=business,
    )

    form = SupplierForm(
        request.POST or None,
        instance=supplier,
        business=business,
    )

    if request.method == "POST" and form.is_valid():
        supplier = form.save()

        messages.success(
            request,
            f'Se actualizaron los datos de "{supplier.name}".',
        )

        return redirect(
            "catalog:supplier_list"
        )

    context = {
        "business": business,
        "supplier": supplier,
        "form": form,
        "page_title": "Editar proveedor",
        "submit_label": "Guardar cambios",
    }

    return render(
        request,
        "catalog/supplier_form.html",
        context,
    )


@login_required
@require_POST
def supplier_toggle_active(request, pk):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    supplier = get_object_or_404(
        Supplier,
        pk=pk,
        business=business,
    )

    supplier.is_active = not supplier.is_active

    supplier.save(
        update_fields=[
            "is_active",
            "updated_at",
        ]
    )

    status = (
        "activado"
        if supplier.is_active
        else "desactivado"
    )

    messages.success(
        request,
        f'El proveedor "{supplier.name}" fue {status}.',
    )

    return redirect(
        "catalog:supplier_list"
    )

@login_required
def product_list(request):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    products = (
        business.products
        .annotate(
            offer_count=Count("offers")
        )
        .order_by(
            "brand",
            "name",
        )
    )

    context = {
        "business": business,
        "products": products,
    }

    return render(
        request,
        "catalog/product_list.html",
        context,
    )


@login_required
def product_create(request):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    form = ProductForm(
        request.POST or None,
        business=business,
    )

    if request.method == "POST" and form.is_valid():
        product = form.save(commit=False)
        product.business = business
        product.save()

        messages.success(
            request,
            f'Se registró el producto "{product}".',
        )

        return redirect(
            "catalog:product_list"
        )

    context = {
        "business": business,
        "form": form,
        "page_title": "Registrar producto",
        "submit_label": "Guardar producto",
    }

    return render(
        request,
        "catalog/product_form.html",
        context,
    )


@login_required
def product_update(request, pk):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    product = get_object_or_404(
        Product,
        pk=pk,
        business=business,
    )

    form = ProductForm(
        request.POST or None,
        instance=product,
        business=business,
    )

    if request.method == "POST" and form.is_valid():
        product = form.save()

        messages.success(
            request,
            f'Se actualizaron los datos de "{product}".',
        )

        return redirect(
            "catalog:product_list"
        )

    context = {
        "business": business,
        "product": product,
        "form": form,
        "page_title": "Editar producto",
        "submit_label": "Guardar cambios",
    }

    return render(
        request,
        "catalog/product_form.html",
        context,
    )


@login_required
@require_POST
def product_toggle_active(request, pk):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    product = get_object_or_404(
        Product,
        pk=pk,
        business=business,
    )

    product.is_active = not product.is_active

    product.save(
        update_fields=[
            "is_active",
            "updated_at",
        ]
    )

    status = (
        "activado"
        if product.is_active
        else "desactivado"
    )

    messages.success(
        request,
        f'El producto "{product}" fue {status}.',
    )

    return redirect(
        "catalog:product_list"
    )

@login_required
def offer_list(request):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    offers = (
        SupplierOffer.objects
        .filter(
            supplier__business=business,
            product__business=business,
        )
        .select_related(
            "supplier",
            "product",
        )
        .order_by(
            "product__brand",
            "product__name",
            "supplier__name",
        )
    )

    context = {
        "business": business,
        "offers": offers,
    }

    return render(
        request,
        "catalog/offer_list.html",
        context,
    )


@login_required
def offer_create(request):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    if request.method == "POST":
        form = SupplierOfferForm(
            request.POST,
            business=business,
        )

        if form.is_valid():
            offer = form.save()

            messages.success(
                request,
                (
                    f'La oferta de "{offer.product.name}" '
                    f'para "{offer.supplier.name}" fue creada correctamente.'
                ),
            )

            return redirect(
                "catalog:offer_list",
            )

    else:
        initial = {}

        supplier_id = request.GET.get("supplier")

        if supplier_id:
            selected_supplier = Supplier.objects.filter(
                pk=supplier_id,
                business=business,
            ).first()

            if selected_supplier is not None:
                initial["supplier"] = selected_supplier.pk

        form = SupplierOfferForm(
            business=business,
            initial=initial,
        )

    context = {
        "business": business,
        "form": form,
        "page_title": "Nueva oferta",
        "submit_label": "Crear oferta",
    }

    return render(
        request,
        "catalog/offer_form.html",
        context,
    )


@login_required
def offer_update(request, pk):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    offer = get_object_or_404(
        SupplierOffer.objects.select_related(
            "supplier",
            "product",
        ),
        pk=pk,
        supplier__business=business,
        product__business=business,
    )

    form = SupplierOfferForm(
        request.POST or None,
        instance=offer,
        business=business,
    )

    if request.method == "POST" and form.is_valid():
        offer = form.save()

        messages.success(
            request,
            (
                f'Se actualizó la oferta de "{offer.supplier}" '
                f'para "{offer.product}".'
            ),
        )

        return redirect(
            "catalog:offer_list"
        )

    context = {
        "business": business,
        "offer": offer,
        "form": form,
        "page_title": "Editar oferta",
        "submit_label": "Guardar cambios",
    }

    return render(
        request,
        "catalog/offer_form.html",
        context,
    )


@login_required
@require_POST
def offer_toggle_available(request, pk):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    offer = get_object_or_404(
        SupplierOffer,
        pk=pk,
        supplier__business=business,
        product__business=business,
    )

    offer.available = not offer.available

    offer.save(
        update_fields=[
            "available",
            "updated_at",
        ]
    )

    status = (
        "marcada como disponible"
        if offer.available
        else "marcada como no disponible"
    )

    messages.success(
        request,
        (
            f'La oferta de "{offer.supplier}" '
            f'para "{offer.product}" fue {status}.'
        ),
    )

    return redirect(
        "catalog:offer_list"
    )

@login_required
def supplier_delete(request, pk):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    supplier = get_object_or_404(
        Supplier,
        pk=pk,
        business=business,
    )

    offer_count = supplier.offers.count()

    context = {
        "business": business,
        "supplier": supplier,
        "offer_count": offer_count,
        "confirmation_name": "",
    }

    if request.method == "POST":
        confirmation_name = request.POST.get(
            "confirmation_name",
            "",
        ).strip()

        deletion_confirmed = (
            request.POST.get("confirm_delete") == "on"
        )

        confirmation_errors = []

        if not deletion_confirmed:
            confirmation_errors.append(
                "Debés aceptar que las ofertas asociadas también serán eliminadas."
            )

        if confirmation_name != supplier.name:
            confirmation_errors.append(
                "El nombre ingresado no coincide con el nombre del proveedor."
            )

        if confirmation_errors:
            context["confirmation_name"] = confirmation_name
            context["confirmation_errors"] = confirmation_errors

            return render(
                request,
                "catalog/supplier_confirm_delete.html",
                context,
            )

        supplier_name = supplier.name
        deleted_offer_count = offer_count

        with transaction.atomic():
            supplier.delete()

        messages.success(
            request,
            (
                f'El proveedor "{supplier_name}" fue eliminado junto con '
                f"{deleted_offer_count} oferta(s) asociada(s)."
            ),
        )

        return redirect(
            "catalog:supplier_list",
        )

    return render(
        request,
        "catalog/supplier_confirm_delete.html",
        context,
    )

@login_required
def supplier_detail(request, pk):
    business = get_user_business(request.user)

    if business is None:
        return render(
            request,
            "catalog/no_business.html",
        )

    supplier = get_object_or_404(
        Supplier,
        pk=pk,
        business=business,
    )

    offers = (
        supplier.offers
        .filter(
            product__business=business,
        )
        .select_related(
            "product",
        )
        .order_by(
            "product__brand",
            "product__name",
        )
    )

    context = {
        "business": business,
        "supplier": supplier,
        "offers": offers,
        "offer_count": offers.count(),
    }

    return render(
        request,
        "catalog/supplier_detail.html",
        context,
    )