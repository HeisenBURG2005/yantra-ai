from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class OrderFinancialData(BaseModel):

    order_id: str

    product_name: str | None = None

    fulfillment_status: Literal["delivered", "rto"]

    selling_price: Decimal = Field(ge=0)
    product_cost: Decimal = Field(ge=0)

    advertising_cost: Decimal = Field(ge=0)
    shipping_cost: Decimal = Field(ge=0)
    packaging_cost: Decimal = Field(ge=0)
    payment_fee: Decimal = Field(ge=0)

    refund_amount: Decimal = Field(default=Decimal("0"), ge=0)

    return_shipping_cost: Decimal = Field(
        default=Decimal("0"), ge=0
    )

    payment_fee_refunded: Decimal = Field(
        default=Decimal("0"), ge=0
    )

    inventory_recovered_value: Decimal = Field(
        default=Decimal("0"), ge=0
    )

    @model_validator(mode="after")
    def validate_financial_data(self):

        if self.refund_amount > self.selling_price:
            raise ValueError("Refund cannot exceed selling price")

        if self.payment_fee_refunded > self.payment_fee:
            raise ValueError("Refunded payment fee cannot exceed payment fee")

        if self.inventory_recovered_value > self.product_cost:
            raise ValueError("Recovered inventory value cannot exceed product cost")

        if self.fulfillment_status == "rto" and self.refund_amount > 0:
            raise ValueError("RTO orders cannot have customer refunds in this model")

        return self
