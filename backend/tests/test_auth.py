import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.database import Base
from app.models import SessionToken
from app.services.auth import (
    authenticate,
    create_session,
    create_user,
    delete_session,
    get_user_by_token,
    hash_password,
    verify_password,
)


@pytest.fixture
def db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'auth_test.db'}")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    engine.dispose()


def test_password_hash_and_verify():
    stored = hash_password("correct-horse")
    assert "correct-horse" not in stored
    assert verify_password("correct-horse", stored)
    assert not verify_password("wrong-password", stored)
    assert hash_password("correct-horse") != stored


def test_create_user_and_login(db):
    user = create_user(db, "Owner@Shop.com", "strong-pass-1")
    assert user.email == "owner@shop.com"
    assert authenticate(db, "OWNER@shop.com", "strong-pass-1").id == user.id
    assert authenticate(db, "owner@shop.com", "wrong-pass-1") is None
    assert authenticate(db, "nobody@shop.com", "strong-pass-1") is None


def test_duplicate_email_is_rejected(db):
    create_user(db, "owner@shop.com", "strong-pass-1")
    with pytest.raises(ValueError, match="already exists"):
        create_user(db, "OWNER@shop.com", "another-pass-1")


def test_short_password_is_rejected(db):
    with pytest.raises(ValueError, match="at least 8"):
        create_user(db, "owner@shop.com", "short")


def test_bad_email_is_rejected(db):
    with pytest.raises(ValueError, match="Invalid email"):
        create_user(db, "not-an-email", "strong-pass-1")


def test_each_user_gets_own_business_id(db):
    first = create_user(db, "a@shop.com", "strong-pass-1")
    second = create_user(db, "b@shop.com", "strong-pass-1")
    assert first.business_id != second.business_id
    assert first.business_id.startswith("biz-")


def test_session_token_finds_the_user(db):
    user = create_user(db, "owner@shop.com", "strong-pass-1")
    token = create_session(db, user)
    assert get_user_by_token(db, token).id == user.id


def test_token_is_not_stored_in_plain_text(db):
    user = create_user(db, "owner@shop.com", "strong-pass-1")
    token = create_session(db, user)
    rows = db.scalars(select(SessionToken)).all()
    assert len(token) >= 40
    assert all(row.token_hash != token for row in rows)


def test_unknown_or_empty_token_gives_nobody(db):
    assert get_user_by_token(db, "not-a-real-token") is None
    assert get_user_by_token(db, "") is None


def test_expired_token_gives_nobody(db):
    user = create_user(db, "owner@shop.com", "strong-pass-1")
    token = create_session(db, user, hours=-1)
    assert get_user_by_token(db, token) is None


def test_logout_removes_the_session(db):
    user = create_user(db, "owner@shop.com", "strong-pass-1")
    token = create_session(db, user)
    delete_session(db, token)
    assert get_user_by_token(db, token) is None
