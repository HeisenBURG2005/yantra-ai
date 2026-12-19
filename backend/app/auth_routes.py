import os

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.auth import (
    SESSION_HOURS,
    authenticate,
    create_session,
    create_user,
    delete_session,
    get_user_by_token,
    normalize_email,
)
from app.services.rate_limit import FailureLimiter

router = APIRouter()

COOKIE_NAME = "yantra_session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

LOGIN_WINDOW_SECONDS = 15 * 60
email_limiter = FailureLimiter(max_failures=5, window_seconds=LOGIN_WINDOW_SECONDS)
ip_limiter = FailureLimiter(max_failures=20, window_seconds=LOGIN_WINDOW_SECONDS)
signup_limiter = FailureLimiter(max_failures=10, window_seconds=60 * 60)


class Credentials(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=128)


def set_session_cookie(response: Response, token: str):
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=SESSION_HOURS * 3600,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )


def get_current_user(
    session_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    user = get_user_by_token(db, session_token)
    if user is None:
        raise HTTPException(status_code=401, detail="Please log in")
    return user


@router.post("/signup")
def signup(
    credentials: Credentials,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    ip_key = request.client.host if request.client else "unknown"

    if signup_limiter.is_blocked(ip_key):
        raise HTTPException(
            status_code=429,
            detail="Too many sign-ups from this address. Try again later.",
        )
    signup_limiter.record_failure(ip_key)

    try:
        user = create_user(db, credentials.email, credentials.password)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    set_session_cookie(response, create_session(db, user))
    return {"email": user.email}


@router.post("/login")
def login(
    credentials: Credentials,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    email_key = normalize_email(credentials.email)
    ip_key = request.client.host if request.client else "unknown"

    if email_limiter.is_blocked(email_key) or ip_limiter.is_blocked(ip_key):
        raise HTTPException(
            status_code=429,
            detail="Too many failed attempts. Try again in 15 minutes.",
        )

    user = authenticate(db, credentials.email, credentials.password)
    if user is None:
        email_limiter.record_failure(email_key)
        ip_limiter.record_failure(ip_key)
        raise HTTPException(status_code=401, detail="Wrong email or password")

    email_limiter.reset(email_key)
    set_session_cookie(response, create_session(db, user))
    return {"email": user.email}


@router.post("/logout")
def logout(
    response: Response,
    session_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    if session_token:
        delete_session(db, session_token)
    response.delete_cookie(COOKIE_NAME)
    return {"status": "logged out"}


@router.get("/me")
def me(user=Depends(get_current_user)):
    return {"email": user.email}
