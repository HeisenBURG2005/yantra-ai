from decimal import Decimal

import pytest

from app.services.csv_import import parse_orders_csv

HEADER = (
    "order_id,fulfillment_status,selling_price,product_cost,"
    "advertising_cost,shipping_cost,packaging_cost,payment_fee,refund_amount"
)


def test_parse_valid_csv():
    text = "\n".join([
        HEADER,
        "ORD001,delivered,1499,500,250,80,30,20,200",
        "ORD002,rto,1499,500,250,80,30,0,",
    ])
    orders = parse_orders_csv(text)
    assert len(orders) == 2
    assert orders[0].refund_amount == Decimal("200")
    assert orders[1].fulfillment_status == "rto"
    assert orders[1].refund_amount == Decimal("0")


def test_missing_column_is_reported():
    text = "\n".join([
        "order_id,fulfillment_status,selling_price",
        "ORD001,delivered,1499",
    ])
    with pytest.raises(ValueError, match="payment_fee"):
        parse_orders_csv(text)


def test_bad_row_reports_row_number():
    text = "\n".join([
        HEADER,
        "ORD001,delivered,1499,500,250,80,30,20,200",
        "ORD002,delivered,1499,500,250,80,30,20,2000",
    ])
    with pytest.raises(ValueError, match="Row 3"):
        parse_orders_csv(text)


def test_duplicate_order_id_is_rejected():
    text = "\n".join([
        HEADER,
        "ORD001,delivered,1499,500,250,80,30,20,200",
        "ORD001,rto,1499,500,250,80,30,0,",
    ])
    with pytest.raises(ValueError, match="duplicate"):
        parse_orders_csv(text)


def test_product_name_column_is_read():
    text = "\n".join([
        HEADER + ",product_name",
        "ORD001,delivered,1499,500,250,80,30,20,200,Kurta",
        "ORD002,rto,1499,500,250,80,30,0,,",
    ])
    orders = parse_orders_csv(text)
    assert orders[0].product_name == "Kurta"
    assert orders[1].product_name is None


def test_sample_csv_is_valid():
    from app.services.csv_import import SAMPLE_CSV

    orders = parse_orders_csv(SAMPLE_CSV)
    assert len(orders) == 4
    assert orders[0].product_name == "Kurta"
