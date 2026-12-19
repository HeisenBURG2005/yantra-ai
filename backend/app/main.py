from fastapi import FastAPI

from app.schemas.order import OrderFinancialData
from app.services.profit_engine import calculate_order_financials

app = FastAPI(
    title="yantra.ai",
    description="D2C Profitability Intelligence Platform",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to yantra.ai!",
        "status": "Backend is running"
    }


@app.post("/calculate-order-profit")
def calculate_order_profit_endpoint(order: OrderFinancialData):
    result = calculate_order_financials(order)
    return {key: str(value) for key, value in result.items()}
