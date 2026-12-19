from decimal import Decimal

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response

from app.web_page import PAGE

from app.schemas.order import OrderFinancialData
from app.services.csv_import import SAMPLE_CSV, parse_orders_csv
from app.services.profit_engine import (
    calculate_order_financials,
    calculate_batch_summary,
    find_loss_making_orders,
    calculate_efficiency,
    calculate_product_report,
    calculate_ad_waste,
)

app = FastAPI(
    title="yantra.ai",
    description="D2C Profitability Intelligence Platform",
    version="1.0.0"
)


MAX_UPLOAD_BYTES = 5 * 1024 * 1024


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


@app.post("/upload-orders-csv")
async def upload_orders_csv(file: UploadFile = File(...)):
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File is too large (maximum 5 MB)")

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be a text CSV file")

    try:
        orders = parse_orders_csv(text)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {
        "summary": to_text(calculate_batch_summary(orders)),
        "ad_waste": to_text(calculate_ad_waste(orders)),
        "efficiency": to_text(calculate_efficiency(orders)),
        "product_report": [to_text(item) for item in calculate_product_report(orders)],
        "loss_making_orders": [to_text(item) for item in find_loss_making_orders(orders)],
    }



@app.get("/app", response_class=HTMLResponse)
def web_app():
    return PAGE







@app.get("/sample-orders.csv")
def sample_orders_csv():
    return Response(
        content=SAMPLE_CSV,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="sample_orders.csv"'},
    )
