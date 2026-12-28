from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import engine
from models import User

DEMO_EMAIL = "local-demo@vulnscope.invalid"


def get_db():
    with Session(engine) as db:
        yield db


def get_current_user(db: Session = Depends(get_db)):
    user = db.scalar(
        select(User).where(User.email == DEMO_EMAIL)
    )

    if user is None:
        raise HTTPException(503, "Development user not initialized")

    return user


if __name__ == "__main__":
    with Session(engine) as db:
        user = db.scalar(
            select(User).where(User.email == DEMO_EMAIL)
        )

        if user is None:
            user = User(
                name="Local Demo User",
                email=DEMO_EMAIL,
                password_hash="!disabled"
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        print("Development user ID:", user.id)
