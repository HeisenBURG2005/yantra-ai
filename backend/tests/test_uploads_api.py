from fastapi.testclient import TestClient

from app.main import app

CSV_TEXT = "\n".join([
    "order_id,fulfillment_status,selling_price,product_cost,advertising_cost,"
    "shipping_cost,packaging_cost,payment_fee,refund_amount",
    "ORD001,delivered,1499,500,250,80,30,20,200",
    "ORD002,rto,1499,500,250,80,30,0,",
])


def logged_in_client(email):
    client = TestClient(app)
    response = client.post(
        "/signup", json={"email": email, "password": "strong-pass-1"}
    )
    assert response.status_code == 200
    return client


def upload(client, text=CSV_TEXT):
    return client.post(
        "/upload-orders-csv",
        files={"file": ("orders.csv", text.encode("utf-8"), "text/csv")},
    )


def test_upload_is_saved_and_listed():
    shop_a = logged_in_client("a@shop.com")
    response = upload(shop_a)
    assert response.status_code == 200
    upload_id = response.json()["upload_id"]

    listing = shop_a.get("/uploads").json()
    assert len(listing) == 1
    assert listing[0]["id"] == upload_id
    assert listing[0]["filename"] == "orders.csv"
    assert listing[0]["order_count"] == 2


def test_saved_result_matches_the_upload():
    shop_a = logged_in_client("a@shop.com")
    upload_id = upload(shop_a).json()["upload_id"]
    saved = shop_a.get(f"/uploads/{upload_id}").json()
    assert saved["summary"]["total_profit"] == "-441"
    assert saved["filename"] == "orders.csv"


def test_other_business_cannot_see_upload():
    shop_a = logged_in_client("a@shop.com")
    shop_b = logged_in_client("b@shop.com")
    upload_id = upload(shop_a).json()["upload_id"]

    assert shop_b.get("/uploads").json() == []
    assert shop_b.get(f"/uploads/{upload_id}").status_code == 404
    assert len(shop_a.get("/uploads").json()) == 1


def test_uploads_need_login():
    stranger = TestClient(app)
    assert upload(stranger).status_code == 401
    assert stranger.get("/uploads").status_code == 401
    assert stranger.get("/uploads/1").status_code == 401


def test_missing_upload_is_404():
    shop_a = logged_in_client("a@shop.com")
    assert shop_a.get("/uploads/9999").status_code == 404


def test_bad_csv_is_not_saved():
    shop_a = logged_in_client("a@shop.com")
    response = upload(
        shop_a, text="order_id,fulfillment_status\nORD001,delivered"
    )
    assert response.status_code == 400
    assert shop_a.get("/uploads").json() == []
