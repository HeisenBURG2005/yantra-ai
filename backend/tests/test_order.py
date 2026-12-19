from decimal import Decimal

from app.schemas.order import OrderFinancialData

order = OrderFinancialData(
    order_id="ORD001",
    fulfillment_status="delivered",
    selling_price=Decimal("1499"),
    product_cost=Decimal("500"),
    advertising_cost=Decimal("250"),
    shipping_cost=Decimal("80"),
    packaging_cost=Decimal("30"),
    payment_fee=Decimal("25")
)

print("ORDER VALIDATION SUCCESSFUL!")
print(order.model_dump())