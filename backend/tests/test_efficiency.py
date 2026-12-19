from decimal import Decimal

from app.schemas.order import OrderFinancialData
from app.services.profit_engine import calculate_efficiency


def make_order(order_id, status, ad_cost):
    return OrderFinancialData(
        order_id=order_id,
        fulfillment_status=status,
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal(ad_cost),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("0"),
    )


def test_efficiency_numbers():
    orders = [
        make_order("ORD001", "delivered", "250"),
        make_order("ORD002", "rto", "250"),
    ]
    result = calculate_efficiency(orders)
    assert result["reported_roas"] == Decimal("6.00")
    assert result["real_roas"] == Decimal("3.00")
    assert result["profit_margin_percent"] == Decimal("-14.74")


def test_efficiency_with_no_orders():
    result = calculate_efficiency([])
    assert result["reported_roas"] == Decimal("0")
    assert result["real_roas"] == Decimal("0")
    assert result["profit_margin_percent"] == Decimal("0")
