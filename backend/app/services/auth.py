import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SessionToken, User

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
SESSION_HOURS = 24 * 7
SCRYPT_N = 2 ** 14


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=8, p=1, dklen=32
    )
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    actual = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=8, p=1, dklen=32
    )
    return hmac.compare_digest(actual, expected)


DUMMY_HASH = hash_password("not-a-real-password")


def normalize_email(email):
    return email.strip().lower()


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_user(db: Session, email, password):
    email = normalize_email(email)
    if len(email) > 255 or not EMAIL_PATTERN.match(email):
        raise ValueError("Invalid email address")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError("Password must be at least 8 characters")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError("Password is too long")

    existing = db.scalars(select(User).where(User.email == email)).first()
    if existing is not None:
        raise ValueError("An account with this email already exists")

    user = User(
        email=email,
        password_hash=hash_password(password),
        business_id="biz-" + secrets.token_hex(8),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email, password):
    user = db.scalars(
        select(User).where(User.email == normalize_email(email))
    ).first()
    if user is None:
        verify_password(password, DUMMY_HASH)
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_session(db: Session, user, hours=SESSION_HOURS):
    token = secrets.token_urlsafe(32)
    db.add(
        SessionToken(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=now_utc() + timedelta(hours=hours),
        )
    )
    db.commit()
    return token


def get_user_by_token(db: Session, token):
    if not token:
        return None
    row = db.scalars(
        select(SessionToken).where(SessionToken.token_hash == hash_token(token))
    ).first()
    if row is None or row.expires_at <= now_utc():
        return None
    return db.get(User, row.user_id)


def delete_session(db: Session, token):
    row = db.scalars(
        select(SessionToken).where(SessionToken.token_hash == hash_token(token))
    ).first()
    if row is not None:
        db.delete(row)
        db.commit()
