import json
import re
from contextlib import asynccontextmanager
from decimal import Decimal

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.orm import Session

from app import models  # noqa: F401
from app.database import Base, engine, get_db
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
from app.services.upload_store import get_upload, list_uploads, save_upload
from app.auth_routes import router as auth_router
from app.web_page import PAGE


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="yantra.ai",
    description="D2C Profitability Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
BUSINESS_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def to_text(result):
    return {
        key: str(value) if isinstance(value, Decimal) else value
        for key, value in result.items()
    }


def get_business_id(x_business_id: str = Header(default="demo-business")):
    if not BUSINESS_ID_PATTERN.match(x_business_id):
        raise HTTPException(status_code=400, detail="Invalid business id")
    return x_business_id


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
async def upload_orders_csv(
    file: UploadFile = File(...),
    business_id: str = Depends(get_business_id),
    db: Session = Depends(get_db),
):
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

    result = {
        "summary": to_text(calculate_batch_summary(orders)),
        "ad_waste": to_text(calculate_ad_waste(orders)),
        "efficiency": to_text(calculate_efficiency(orders)),
        "loss_making_orders": [to_text(item) for item in find_loss_making_orders(orders)],
        "product_report": [to_text(item) for item in calculate_product_report(orders)],
    }

    saved = save_upload(
        db, business_id, (file.filename or "orders.csv")[:255], text, result
    )
    result["upload_id"] = saved.id
    return result


@app.get("/uploads")
def list_saved_uploads(
    business_id: str = Depends(get_business_id),
    db: Session = Depends(get_db),
):
    return [
        {
            "id": item.id,
            "filename": item.filename,
            "created_at": item.created_at.isoformat(),
            "order_count": item.order_count,
        }
        for item in list_uploads(db, business_id)
    ]


@app.get("/uploads/{upload_id}")
def read_saved_upload(
    upload_id: int,
    business_id: str = Depends(get_business_id),
    db: Session = Depends(get_db),
):
    upload = get_upload(db, business_id, upload_id)
    if upload is None:
        raise HTTPException(status_code=404, detail="Upload not found")

    result = json.loads(upload.result_json)
    result["upload_id"] = upload.id
    result["filename"] = upload.filename
    return result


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

