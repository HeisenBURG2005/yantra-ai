from decimal import Decimal

from app.schemas.order import OrderFinancialData
from app.services.profit_engine import find_loss_making_orders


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


def test_losses_are_listed_worst_first():
    orders = [
        make_order("ORD001", "delivered", "250"),
        make_order("ORD002", "rto", "250"),
        make_order("ORD003", "delivered", "1500"),
    ]
    losses = find_loss_making_orders(orders)
    assert [item["order_id"] for item in losses] == ["ORD002", "ORD003"]
    assert losses[0]["actual_profit"] == Decimal("-860")
    assert losses[1]["actual_profit"] == Decimal("-611")


def test_no_losses_gives_empty_list():
    orders = [make_order("ORD001", "delivered", "250")]
    assert find_loss_making_orders(orders) == []
