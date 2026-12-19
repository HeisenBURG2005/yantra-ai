from decimal import Decimal
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_calculate_rto_order_endpoint():
    response = client.post(
        "/calculate-order-profit",
        json={
            "order_id": "ORD002",
            "fulfillment_status": "rto",
            "selling_price": 1499,
            "product_cost": 500,
            "advertising_cost": 250,
            "shipping_cost": 80,
            "packaging_cost": 30,
            "payment_fee": 0,
            "return_shipping_cost": 80,
            "inventory_recovered_value": 500,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["revenue"] == "0"
    assert data["total_cost"] == "440"
    assert data["actual_profit"] == "-440"


def test_refund_bigger_than_price_is_rejected():
    response = client.post(
        "/calculate-order-profit",
        json={
            "order_id": "ORD003",
            "fulfillment_status": "delivered",
            "selling_price": 1499,
            "product_cost": 500,
            "advertising_cost": 250,
            "shipping_cost": 80,
            "packaging_cost": 30,
            "payment_fee": 20,
            "refund_amount": 2000,
        },
    )
    assert response.status_code == 422


def test_batch_summary_endpoint():
    response = client.post(
        "/calculate-batch-summary",
        json=[
            {
                "order_id": "ORD002",
                "fulfillment_status": "rto",
                "selling_price": 1499,
                "product_cost": 500,
                "advertising_cost": 250,
                "shipping_cost": 80,
                "packaging_cost": 30,
                "payment_fee": 0,
                "return_shipping_cost": 80,
                "inventory_recovered_value": 500,
            },
            {
                "order_id": "ORD001",
                "fulfillment_status": "delivered",
                "selling_price": 1499,
                "product_cost": 500,
                "advertising_cost": 250,
                "shipping_cost": 80,
                "packaging_cost": 30,
                "payment_fee": 20,
                "refund_amount": 200,
            },
        ],
    )
    assert response.status_code == 200
    data = response.json()
    assert data["order_count"] == 2
    assert data["total_revenue"] == "1299"
    assert data["total_cost"] == "1320"
    assert data["total_profit"] == "-21"


def test_ad_waste_endpoint():
    order = {
        "selling_price": 1499,
        "product_cost": 500,
        "advertising_cost": 250,
        "shipping_cost": 80,
        "packaging_cost": 30,
        "payment_fee": 0,
    }
    response = client.post(
        "/calculate-ad-waste",
        json=[
            {**order, "order_id": "ORD001", "fulfillment_status": "delivered"},
            {**order, "order_id": "ORD002", "fulfillment_status": "rto"},
        ],
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_ad_spend"] == "500"
    assert data["ad_spend_on_rto_orders"] == "250"
    assert Decimal(data["ad_waste_percent"]) == Decimal("50")



CSV_HEADER = (
    "order_id,fulfillment_status,selling_price,product_cost,"
    "advertising_cost,shipping_cost,packaging_cost,payment_fee,refund_amount"
)


def test_upload_csv_gives_summary_and_ad_waste():
    csv_text = "\n".join([
        CSV_HEADER,
        "ORD001,delivered,1499,500,250,80,30,20,200",
        "ORD002,rto,1499,500,250,80,30,0,",
    ])
    response = client.post(
        "/upload-orders-csv",
        files={"file": ("orders.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["summary"]["order_count"] == 2
    assert Decimal(data["summary"]["total_revenue"]) == Decimal("1299")
    assert Decimal(data["summary"]["total_cost"]) == Decimal("1740")
    assert Decimal(data["summary"]["total_profit"]) == Decimal("-441")
    assert Decimal(data["ad_waste"]["ad_waste_percent"]) == Decimal("50")


def test_upload_csv_with_missing_column_is_rejected():
    csv_text = "order_id,fulfillment_status,selling_price\nORD001,delivered,1499"
    response = client.post(
        "/upload-orders-csv",
        files={"file": ("orders.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 400
    assert "payment_fee" in response.json()["detail"]


def test_web_page_loads():
    response = client.get("/app")
    assert response.status_code == 200
    assert "yantra.ai" in response.text
    assert "/upload-orders-csv" in response.text


def test_upload_csv_lists_loss_making_orders():
    csv_text = "\n".join([
        CSV_HEADER,
        "ORD001,delivered,1499,500,250,80,30,20,200",
        "ORD002,rto,1499,500,250,80,30,0,",
    ])
    response = client.post(
        "/upload-orders-csv",
        files={"file": ("orders.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    losses = response.json()["loss_making_orders"]
    assert len(losses) == 1
    assert losses[0]["order_id"] == "ORD002"
    assert Decimal(losses[0]["actual_profit"]) == Decimal("-860")


def test_web_page_has_loss_section():
    response = client.get("/app")
    assert "loss-title" in response.text
    assert "showLosses" in response.text


def test_upload_csv_has_efficiency_numbers():
    csv_text = "\n".join([
        CSV_HEADER,
        "ORD001,delivered,1499,500,250,80,30,20,200",
        "ORD002,rto,1499,500,250,80,30,0,",
    ])
    response = client.post(
        "/upload-orders-csv",
        files={"file": ("orders.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    efficiency = response.json()["efficiency"]
    assert Decimal(efficiency["reported_roas"]) == Decimal("6.00")
    assert Decimal(efficiency["real_roas"]) == Decimal("2.60")
    assert Decimal(efficiency["profit_margin_percent"]) == Decimal("-33.95")


def test_web_page_shows_roas_and_margin():
    response = client.get("/app")
    assert "real_roas" in response.text
    assert "profit_margin_percent" in response.text


def test_upload_csv_with_duplicate_order_is_rejected():
    csv_text = "\n".join([
        CSV_HEADER,
        "ORD001,delivered,1499,500,250,80,30,20,200",
        "ORD001,delivered,1499,500,250,80,30,20,200",
    ])
    response = client.post(
        "/upload-orders-csv",
        files={"file": ("orders.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 400
    assert "duplicate" in response.json()["detail"]


def test_upload_csv_has_product_report():
    csv_text = "\n".join([
        CSV_HEADER + ",product_name",
        "ORD001,delivered,1499,500,250,80,30,20,200,Kurta",
        "ORD002,rto,1499,500,250,80,30,0,,Kurta",
        "ORD003,delivered,1499,500,250,80,30,0,,Saree",
    ])
    response = client.post(
        "/upload-orders-csv",
        files={"file": ("orders.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    report = response.json()["product_report"]
    assert report[0]["product_name"] == "Saree"
    assert report[1]["product_name"] == "Kurta"
    assert report[1]["orders"] == 2
    assert Decimal(report[1]["actual_profit"]) == Decimal("-441")


def test_web_page_has_product_section():
    response = client.get("/app")
    assert "product-title" in response.text
    assert "showProducts" in response.text


def test_upload_too_large_file_is_rejected():
    big_file = b"a" * (5 * 1024 * 1024 + 1)
    response = client.post(
        "/upload-orders-csv",
        files={"file": ("big.csv", big_file, "text/csv")},
    )
    assert response.status_code == 413
    assert "too large" in response.json()["detail"]


def test_sample_csv_download():
    response = client.get("/sample-orders.csv")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    assert response.text.startswith("order_id,fulfillment_status")


def test_web_page_has_sample_link():
    response = client.get("/app")
    assert "/sample-orders.csv" in response.text


def test_web_page_has_my_uploads_section():
    response = client.get("/app")
    assert "My uploads" in response.text
    assert "loadUploads" in response.text
    assert "/uploads/" in response.text


import pytest


@pytest.fixture(autouse=True)
def logged_in(isolated_database):
    client.post(
        "/signup", json={"email": "tester@shop.com", "password": "strong-pass-1"}
    )


def test_web_page_has_login_box():
    response = client.get("/app")
    assert "auth-panel" in response.text
    assert "/signup" in response.text
    assert "/login" in response.text
    assert "/logout" in response.text
    assert "/me" in response.text


def test_web_page_never_uses_inner_html():
    response = client.get("/app")
    assert "innerHTML" not in response.text
