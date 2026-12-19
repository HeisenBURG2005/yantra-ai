from decimal import Decimal

from app.schemas.order import OrderFinancialData
from app.services.profit_engine import calculate_ad_waste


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


def test_ad_waste_half_wasted():
    orders = [
        make_order("ORD001", "delivered", "250"),
        make_order("ORD002", "rto", "250"),
    ]
    result = calculate_ad_waste(orders)
    assert result["total_ad_spend"] == Decimal("500")
    assert result["ad_spend_on_rto_orders"] == Decimal("250")
    assert result["ad_waste_percent"] == Decimal("50")


def test_ad_waste_with_no_orders():
    result = calculate_ad_waste([])
    assert result["total_ad_spend"] == Decimal("0")
    assert result["ad_waste_percent"] == Decimal("0")


def test_ad_waste_percent_is_rounded_to_two_decimals():
    orders = [
        make_order("ORD001", "delivered", "100"),
        make_order("ORD002", "delivered", "100"),
        make_order("ORD003", "rto", "100"),
    ]
    result = calculate_ad_waste(orders)
    assert result["ad_waste_percent"] == Decimal("33.33")
