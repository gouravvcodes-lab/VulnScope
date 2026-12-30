import settings
from demo import create_guest, DEMO_SECONDS
from rate_limit import enforce_login_limit, enforce_registration_limit
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dependencies import get_db
from models import User
from security import hash_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    name: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=1, max_length=120
    )]
    email: EmailStr
    password: SecretStr = Field(min_length=15, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    created_at: datetime


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    if settings.DEMO_MODE:
        raise HTTPException(403, "Use the public guest demo.")
    enforce_registration_limit()

    user = User(
        name=data.name,
        email=str(data.email).lower(),
        password_hash=hash_password(data.password.get_secret_value())
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Registration could not be completed")

    db.refresh(user)
    return user


import secrets
from datetime import timedelta, timezone
from fastapi import Response
from sqlalchemy import select, delete

from models import UserSession
from security import verify_password, hash_session_token
from dependencies import get_current_user, get_bearer_token

SESSION_SECONDS = 8 * 60 * 60
DUMMY_HASH = hash_password(secrets.token_urlsafe(32))


class LoginRequest(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db)
):
    if settings.DEMO_MODE:
        raise HTTPException(403, "Use the public guest demo.")
    enforce_login_limit(str(data.email))

    user = db.scalar(
        select(User).where(User.email == str(data.email).lower())
    )

    enabled = user is not None and user.password_hash.startswith("pbkdf2_sha256$")
    stored = user.password_hash if enabled else DUMMY_HASH

    valid = verify_password(data.password.get_secret_value(), stored)

    if not enabled or not valid:
        raise HTTPException(401, "Invalid email or password")

    token = secrets.token_urlsafe(32)

    session = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=SESSION_SECONDS)
    )

    db.add(session)
    db.commit()

    response.headers["Cache-Control"] = "no-store"

    return TokenResponse(
        access_token=token,
        expires_in=SESSION_SECONDS
    )


@router.post("/demo", response_model=TokenResponse, status_code=201)
def start_demo(db: Session = Depends(get_db)):
    if not settings.DEMO_MODE:
        raise HTTPException(404, "Demo unavailable")
    return TokenResponse(access_token=create_guest(db), expires_in=DEMO_SECONDS)


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout", status_code=204, response_class=Response)
def logout(
    token: str = Depends(get_bearer_token),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db.execute(
        delete(UserSession).where(
            UserSession.user_id == user.id,
            UserSession.token_hash == hash_session_token(token)
        )
    )
    db.commit()

    return Response(status_code=204)

