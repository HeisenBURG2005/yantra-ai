from decimal import Decimal

from app.schemas.order import OrderFinancialData
from app.services.profit_engine import calculate_batch_summary


def test_batch_summary_totals():
    rto_order = OrderFinancialData(
        order_id="ORD002",
        fulfillment_status="rto",
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("0"),
        return_shipping_cost=Decimal("80"),
        inventory_recovered_value=Decimal("500"),
    )
    delivered_order = OrderFinancialData(
        order_id="ORD001",
        fulfillment_status="delivered",
        selling_price=Decimal("1499"),
        product_cost=Decimal("500"),
        advertising_cost=Decimal("250"),
        shipping_cost=Decimal("80"),
        packaging_cost=Decimal("30"),
        payment_fee=Decimal("20"),
        refund_amount=Decimal("200"),
    )

    summary = calculate_batch_summary([rto_order, delivered_order])

    assert summary["order_count"] == 2
    assert summary["delivered_count"] == 1
    assert summary["rto_count"] == 1
    assert summary["total_revenue"] == Decimal("1299")
    assert summary["total_cost"] == Decimal("1320")
    assert summary["total_profit"] == Decimal("-21")
