from decimal import Decimal

from app.schemas.order import OrderFinancialData
from app.services.profit_engine import calculate_product_report


def make_order(order_id, status, ad_cost, product_name=None):
    return OrderFinancialData(
        order_id=order_id,
        product_name=product_name,
        fulfillment_status=status,
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal(ad_cost),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("0"),
    )


def test_product_report_groups_and_sorts():
    orders = [
        make_order("ORD001", "delivered", "250", "Kurta"),
        make_order("ORD002", "rto", "250", "Kurta"),
        make_order("ORD003", "delivered", "250", "Saree"),
        make_order("ORD004", "delivered", "300"),
    ]
    report = calculate_product_report(orders)
    names = [item["product_name"] for item in report]
    assert names == ["Saree", "Unspecified", "Kurta"]

    kurta = report[2]
    assert kurta["orders"] == 2
    assert kurta["rto_orders"] == 1
    assert kurta["revenue"] == Decimal("1499")
    assert kurta["total_cost"] == Decimal("1720")
    assert kurta["actual_profit"] == Decimal("-221")
