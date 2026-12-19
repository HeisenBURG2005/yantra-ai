import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.database import Base
from app.services.upload_store import get_upload, list_uploads, save_upload

RESULT = {"summary": {"order_count": 2, "total_profit": "-21"}}


@pytest.fixture
def db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    engine.dispose()


def test_save_and_read_back(db):
    saved = save_upload(db, "shop-a", "orders.csv", "a,b\n1,2", RESULT)
    found = get_upload(db, "shop-a", saved.id)
    assert found.filename == "orders.csv"
    assert found.order_count == 2
    assert found.csv_text == "a,b\n1,2"
    assert json.loads(found.result_json)["summary"]["total_profit"] == "-21"


def test_list_shows_newest_first(db):
    first = save_upload(db, "shop-a", "one.csv", "x", RESULT)
    second = save_upload(db, "shop-a", "two.csv", "y", RESULT)
    ids = [item.id for item in list_uploads(db, "shop-a")]
    assert ids == [second.id, first.id]


def test_business_cannot_see_another_business(db):
    saved = save_upload(db, "shop-a", "orders.csv", "x", RESULT)
    assert get_upload(db, "shop-b", saved.id) is None
    assert list_uploads(db, "shop-b") == []
