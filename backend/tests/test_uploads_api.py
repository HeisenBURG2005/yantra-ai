from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

CSV_TEXT = "\n".join([
    "order_id,fulfillment_status,selling_price,product_cost,advertising_cost,"
    "shipping_cost,packaging_cost,payment_fee,refund_amount",
    "ORD001,delivered,1499,500,250,80,30,20,200",
    "ORD002,rto,1499,500,250,80,30,0,",
])


def upload(business_id=None, text=CSV_TEXT):
    headers = {"X-Business-ID": business_id} if business_id else {}
    return client.post(
        "/upload-orders-csv",
        files={"file": ("orders.csv", text.encode("utf-8"), "text/csv")},
        headers=headers,
    )


def test_upload_is_saved_and_listed():
    response = upload("shop-a")
    assert response.status_code == 200
    upload_id = response.json()["upload_id"]

    listing = client.get("/uploads", headers={"X-Business-ID": "shop-a"}).json()
    assert len(listing) == 1
    assert listing[0]["id"] == upload_id
    assert listing[0]["filename"] == "orders.csv"
    assert listing[0]["order_count"] == 2


def test_saved_result_matches_the_upload():
    upload_id = upload("shop-a").json()["upload_id"]
    saved = client.get(
        f"/uploads/{upload_id}", headers={"X-Business-ID": "shop-a"}
    ).json()
    assert saved["summary"]["total_profit"] == "-441"
    assert saved["filename"] == "orders.csv"


def test_other_business_cannot_see_upload():
    upload_id = upload("shop-a").json()["upload_id"]

    listing = client.get("/uploads", headers={"X-Business-ID": "shop-b"}).json()
    assert listing == []

    response = client.get(
        f"/uploads/{upload_id}", headers={"X-Business-ID": "shop-b"}
    )
    assert response.status_code == 404


def test_default_business_is_used_without_header():
    upload()
    listing = client.get("/uploads").json()
    assert len(listing) == 1


def test_invalid_business_id_is_rejected():
    response = client.get("/uploads", headers={"X-Business-ID": "bad id!"})
    assert response.status_code == 400


def test_missing_upload_is_404():
    response = client.get("/uploads/9999", headers={"X-Business-ID": "shop-a"})
    assert response.status_code == 404


def test_bad_csv_is_not_saved():
    response = upload("shop-a", text="order_id,fulfillment_status\nORD001,delivered")
    assert response.status_code == 400
    listing = client.get("/uploads", headers={"X-Business-ID": "shop-a"}).json()
    assert listing == []
