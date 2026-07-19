from decimal import Decimal

from .models import Product


def compare_product_offers(
    product: Product,
    quantity: int,
) -> dict:
    """
    Compara todas las ofertas disponibles de un producto.

    Tiene en cuenta:
    - Precio unitario.
    - Cantidad solicitada.
    - Cantidad mínima de la oferta.
    - Compra mínima del proveedor.
    - Peso total.
    - Costo fijo de envío.
    - Costo de envío por kilogramo.
    - Envío gratuito a partir de cierto monto.
    """

    quantity_decimal = Decimal(quantity)

    offers = (
        product.offers
        .filter(
            available=True,
            supplier__is_active=True,
        )
        .select_related(
            "supplier",
            "product",
        )
    )

    eligible_offers = []
    excluded_offers = []

    for offer in offers:
        supplier = offer.supplier

        if quantity < offer.minimum_quantity:
            excluded_offers.append(
                {
                    "offer": offer,
                    "reason": (
                        "La cantidad mínima para esta oferta es "
                        f"{offer.minimum_quantity}."
                    ),
                }
            )
            continue

        product_subtotal = (
            offer.unit_price
            * quantity_decimal
        )

        if product_subtotal < supplier.minimum_purchase:
            excluded_offers.append(
                {
                    "offer": offer,
                    "reason": (
                        "El proveedor exige una compra mínima de "
                        f"${supplier.minimum_purchase}."
                    ),
                }
            )
            continue

        total_weight = (
            product.shipping_weight_kg
            * quantity_decimal
        )

        qualifies_for_free_shipping = (
            supplier.free_shipping_from is not None
            and product_subtotal >= supplier.free_shipping_from
        )

        if qualifies_for_free_shipping:
            shipping_cost = Decimal("0.00")
        else:
            shipping_cost = (
                supplier.fixed_shipping_cost
                + (
                    total_weight
                    * supplier.shipping_cost_per_kg
                )
            )

        total_cost = (
            product_subtotal
            + shipping_cost
        )

        effective_unit_cost = (
            total_cost
            / quantity_decimal
        )

        eligible_offers.append(
            {
                "offer": offer,
                "supplier": supplier,
                "unit_price": offer.unit_price,
                "product_subtotal": product_subtotal,
                "total_weight": total_weight,
                "shipping_cost": shipping_cost,
                "total_cost": total_cost,
                "effective_unit_cost": effective_unit_cost,
                "has_free_shipping": qualifies_for_free_shipping,
                "is_best": False,
            }
        )

    eligible_offers.sort(
        key=lambda result: (
            result["total_cost"],
            result["supplier"].name.lower(),
        )
    )

    best_count = 0

    if eligible_offers:
        best_total = eligible_offers[0]["total_cost"]

        for result in eligible_offers:
            result["is_best"] = (
                result["total_cost"] == best_total
            )

        best_count = sum(
            result["is_best"]
            for result in eligible_offers
        )

    return {
        "eligible": eligible_offers,
        "excluded": excluded_offers,
        "best_count": best_count,
    }