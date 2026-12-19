from decimal import Decimal
from app.schemas.order import OrderFinancialData
def calculate_profit(
    selling_price,
    product_cost,
    advertising_cost,
    shipping_cost,
    packaging_cost,
    payment_fee
):
    total_cost = (
        product_cost
        + advertising_cost
        + shipping_cost
        + packaging_cost
        + payment_fee
    )

    profit = selling_price - total_cost

    return {
        "selling_price": selling_price,
        "total_cost": total_cost,
        "actual_profit": profit
    }
def calculate_order_profit(
    order_status,
    selling_price,
    product_cost,
    advertising_cost,
    shipping_cost,
    packaging_cost,
    payment_fee,
    rto_shipping_cost=0
):
    if order_status == "delivered":
        revenue = selling_price
        total_cost = (
            product_cost
            + advertising_cost
            + shipping_cost
            + packaging_cost
            + payment_fee
        )

    elif order_status == "rto":
        revenue = Decimal("0")
        total_cost = (
            advertising_cost
            + shipping_cost
            + packaging_cost
            + rto_shipping_cost
        )

    else:
        raise ValueError("Invalid order status")

    return {
        "order_status": order_status,
        "revenue": revenue,
        "total_cost": total_cost,
        "actual_profit": revenue - total_cost
    }
def calculate_refund_profit(
    refund_amount,
    product_cost,
    advertising_cost,
    shipping_cost,
    packaging_cost,
    payment_fee,
    return_shipping_cost=0
):
    revenue = Decimal("0")

    total_cost = (
        product_cost
        + advertising_cost
        + shipping_cost
        + packaging_cost
        + payment_fee
        + return_shipping_cost
    )

    actual_profit = revenue - total_cost

    return {
        "order_status": "refunded",
        "refund_amount": refund_amount,
        "revenue": revenue,
        "total_cost": total_cost,
        "actual_profit": actual_profit
    }
def calculate_order_financials(order: OrderFinancialData):

    # Calculate revenue
    if order.fulfillment_status == "delivered":
        revenue = order.selling_price - order.refund_amount
    else:
        revenue = Decimal("0")

    # Calculate inventory cost not recovered
    product_cost_incurred = (
        order.product_cost - order.inventory_recovered_value
    )

    # Calculate total expenses
    total_cost = (
        product_cost_incurred
        + order.advertising_cost
        + order.shipping_cost
        + order.packaging_cost
        + order.payment_fee
        - order.payment_fee_refunded
        + order.return_shipping_cost
    )

    actual_profit = revenue - total_cost

    return {
        "order_id": order.order_id,
        "fulfillment_status": order.fulfillment_status,
        "revenue": revenue,
        "total_cost": total_cost,
        "actual_profit": actual_profit
    }



def calculate_batch_summary(orders):
    total_revenue = Decimal("0")
    total_cost = Decimal("0")
    delivered_count = 0
    rto_count = 0

    for order in orders:
        result = calculate_order_financials(order)
        total_revenue += result["revenue"]
        total_cost += result["total_cost"]

        if order.fulfillment_status == "delivered":
            delivered_count += 1
        else:
            rto_count += 1

    return {
        "order_count": len(orders),
        "delivered_count": delivered_count,
        "rto_count": rto_count,
        "total_revenue": total_revenue,
        "total_cost": total_cost,
        "total_profit": total_revenue - total_cost,
    }


def calculate_ad_waste(orders):
    total_ad_spend = Decimal("0")
    ad_spend_on_rto_orders = Decimal("0")

    for order in orders:
        total_ad_spend += order.advertising_cost
        if order.fulfillment_status == "rto":
            ad_spend_on_rto_orders += order.advertising_cost

    if total_ad_spend > 0:
        ad_waste_percent = (ad_spend_on_rto_orders / total_ad_spend * Decimal("100")).quantize(Decimal("0.01"))
    else:
        ad_waste_percent = Decimal("0")

    return {
        "total_ad_spend": total_ad_spend,
        "ad_spend_on_rto_orders": ad_spend_on_rto_orders,
        "ad_waste_percent": ad_waste_percent,
    }



def find_loss_making_orders(orders):
    losses = []

    for order in orders:
        result = calculate_order_financials(order)
        if result["actual_profit"] < 0:
            losses.append({
                "order_id": result["order_id"],
                "fulfillment_status": result["fulfillment_status"],
                "actual_profit": result["actual_profit"],
            })

    losses.sort(key=lambda item: item["actual_profit"])
    return losses


def calculate_efficiency(orders):
    summary = calculate_batch_summary(orders)
    total_ad_spend = sum((o.advertising_cost for o in orders), Decimal("0"))
    gross_sales = sum((o.selling_price for o in orders), Decimal("0"))
    cents = Decimal("0.01")

    if total_ad_spend > 0:
        reported_roas = (gross_sales / total_ad_spend).quantize(cents)
        real_roas = (summary["total_revenue"] / total_ad_spend).quantize(cents)
    else:
        reported_roas = Decimal("0.00")
        real_roas = Decimal("0.00")

    if summary["total_revenue"] > 0:
        profit_margin_percent = (
            summary["total_profit"] / summary["total_revenue"] * Decimal("100")
        ).quantize(cents)
    else:
        profit_margin_percent = Decimal("0.00")

    return {
        "reported_roas": reported_roas,
        "real_roas": real_roas,
        "profit_margin_percent": profit_margin_percent,
    }


def calculate_product_report(orders):
    products = {}

    for order in orders:
        name = order.product_name or "Unspecified"
        result = calculate_order_financials(order)

        if name not in products:
            products[name] = {
                "product_name": name,
                "orders": 0,
                "rto_orders": 0,
                "revenue": Decimal("0"),
                "total_cost": Decimal("0"),
                "actual_profit": Decimal("0"),
            }

        entry = products[name]
        entry["orders"] += 1
        if order.fulfillment_status == "rto":
            entry["rto_orders"] += 1
        entry["revenue"] += result["revenue"]
        entry["total_cost"] += result["total_cost"]
        entry["actual_profit"] += result["actual_profit"]

    report = list(products.values())
    report.sort(key=lambda item: item["actual_profit"], reverse=True)
    return report
