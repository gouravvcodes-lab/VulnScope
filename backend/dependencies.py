import settings
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from database import engine
from models import User, UserSession
from security import hash_session_token

DEMO_EMAIL = "local-demo@vulnscope.invalid"

bearer = HTTPBearer(auto_error=False)


def get_db():
    with Session(engine) as db:
        yield db


def get_bearer_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer)
):
    if credentials is None or len(credentials.credentials) != 43:
        raise HTTPException(
            401, "Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return credentials.credentials


def get_current_user(
    token: str = Depends(get_bearer_token),
    db: Session = Depends(get_db)
):
    query = (
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.token_hash == hash_session_token(token),
            UserSession.expires_at > func.now(),
            User.is_demo.is_(settings.DEMO_MODE)
        )
    )

    if settings.DEMO_MODE:
        query = query.with_for_update(of=User)
    user = db.scalar(query)

    if user is None:
        raise HTTPException(
            401, "Invalid or expired session",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return user
