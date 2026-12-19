import os

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.auth import (
    SESSION_HOURS,
    authenticate,
    create_session,
    create_user,
    delete_session,
    get_user_by_token,
)

router = APIRouter()

COOKIE_NAME = "yantra_session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"


class Credentials(BaseModel):
    email: str
    password: str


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
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        user = create_user(db, credentials.email, credentials.password)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    set_session_cookie(response, create_session(db, user))
    return {"email": user.email}


@router.post("/login")
def login(
    credentials: Credentials,
    response: Response,
    db: Session = Depends(get_db),
):
    user = authenticate(db, credentials.email, credentials.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Wrong email or password")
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
