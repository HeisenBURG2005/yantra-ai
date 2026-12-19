import csv
import io

from pydantic import ValidationError

from app.schemas.order import OrderFinancialData

REQUIRED_COLUMNS = [
    "order_id",
    "fulfillment_status",
    "selling_price",
    "product_cost",
    "advertising_cost",
    "shipping_cost",
    "packaging_cost",
    "payment_fee",
]


def parse_orders_csv(text):
    reader = csv.DictReader(io.StringIO(text))

    if reader.fieldnames is None:
        raise ValueError("CSV file is empty")

    missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))

    orders = []
    seen_ids = set()

    for row_number, row in enumerate(reader, start=2):
        data = {
            key: value.strip()
            for key, value in row.items()
            if key and value is not None and value.strip() != ""
        }
        try:
            order = OrderFinancialData(**data)
        except ValidationError as error:
            first = error.errors()[0]
            raise ValueError(f"Row {row_number}: {first['msg']}")

        if order.order_id in seen_ids:
            raise ValueError(
                f"Row {row_number}: duplicate order_id {order.order_id}"
            )
        seen_ids.add(order.order_id)
        orders.append(order)

    return orders
