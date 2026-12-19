from decimal import Decimal

from fastapi import FastAPI

from app.schemas.order import OrderFinancialData
from app.services.profit_engine import (
    calculate_order_financials,
    calculate_batch_summary,
    calculate_ad_waste,
)

app = FastAPI(
    title="yantra.ai",
    description="D2C Profitability Intelligence Platform",
    version="1.0.0"
)


def to_text(result):
    return {
        key: str(value) if isinstance(value, Decimal) else value
        for key, value in result.items()
    }


@app.get("/")
def home():
    return {
        "message": "Welcome to yantra.ai!",
        "status": "Backend is running"
    }


@app.post("/calculate-order-profit")
def calculate_order_profit_endpoint(order: OrderFinancialData):
    return to_text(calculate_order_financials(order))


@app.post("/calculate-batch-summary")
def calculate_batch_summary_endpoint(orders: list[OrderFinancialData]):
    return to_text(calculate_batch_summary(orders))


@app.post("/calculate-ad-waste")
def calculate_ad_waste_endpoint(orders: list[OrderFinancialData]):
    return to_text(calculate_ad_waste(orders))
