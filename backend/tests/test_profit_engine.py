from decimal import Decimal

from app.schemas.order import OrderFinancialData
from app.services.profit_engine import (
    calculate_profit,
    calculate_order_profit,
    calculate_refund_profit,
    calculate_order_financials,
)


def test_basic_profit():
    result = calculate_profit(
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("20"),
    )
    assert result["total_cost"] == Decimal("880")
    assert result["actual_profit"] == Decimal("619")


def test_delivered_order_profit():
    result = calculate_order_profit(
        order_status="delivered",
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("20"),
    )
    assert result["revenue"] == Decimal("1499")
    assert result["total_cost"] == Decimal("880")
    assert result["actual_profit"] == Decimal("619")


def test_rto_order_profit():
    result = calculate_order_profit(
        order_status="rto",
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("0"),
        rto_shipping_cost=Decimal("80"),
    )
    assert result["revenue"] == Decimal("0")
    assert result["total_cost"] == Decimal("440")
    assert result["actual_profit"] == Decimal("-440")


def test_refund_profit():
    result = calculate_refund_profit(
        refund_amount=Decimal("200"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("20"),
        return_shipping_cost=Decimal("80"),
    )
    assert result["total_cost"] == Decimal("960")
    assert result["actual_profit"] == Decimal("-960")


def test_structured_rto_order():
    order = OrderFinancialData(
        order_id="ORD002",
        fulfillment_status="rto",
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("0"),
        payment_fee_refunded=Decimal("0"),
        refund_amount=Decimal("0"),
        return_shipping_cost=Decimal("80"),
        inventory_recovered_value=Decimal("500"),
    )
    result = calculate_order_financials(order)
    assert result["revenue"] == Decimal("0")

def test_structured_delivered_order():
    order = OrderFinancialData(
        order_id="ORD001",
        fulfillment_status="delivered",
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("20"),
        payment_fee_refunded=Decimal("0"),
        refund_amount=Decimal("200"),
        return_shipping_cost=Decimal("0"),
        inventory_recovered_value=Decimal("0"),
    )
    result = calculate_order_financials(order)
   
   
    assert result["revenue"] == Decimal("1299")
    assert result["total_cost"] == Decimal("880")
    assert result["actual_profit"] == Decimal("419")
   

def test_rto_revenue_is_decimal():
    result = calculate_order_profit(
        order_status="rto",
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("0"),
        rto_shipping_cost=Decimal("80"),
    )
    assert isinstance(result["revenue"], Decimal)


def test_invalid_order_status_raises_error():
    import pytest

    with pytest.raises(ValueError):
        calculate_order_profit(
            order_status="banana",
            selling_price=Decimal("1499"),
            product_cost=Decimal("500"),
            advertising_cost=Decimal("250"),
            shipping_cost=Decimal("80"),
            packaging_cost=Decimal("30"),
            payment_fee=Decimal("0"),
        )
