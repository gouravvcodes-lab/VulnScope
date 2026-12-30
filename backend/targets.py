from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dependencies import get_db, get_current_user
from models import Target, User
from schemas import TargetCreate, TargetResponse

router = APIRouter(prefix="/targets", tags=["Targets"])


@router.post("/", response_model=TargetResponse, status_code=201)
def create_target(
    data: TargetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    if user.is_demo:
        raise HTTPException(403, "The public demo uses a fixed synthetic target.")
    if not data.authorisation_confirmed:
        raise HTTPException(
            400, "Authorisation must be confirmed"
        )

    existing = db.scalar(
        select(Target).where(
            Target.url == str(data.url),
            Target.user_id == user.id
        )
    )

    if existing:
        raise HTTPException(409, "Target already exists")

    target = Target(
        user_id=user.id,
        name=data.name,
        url=str(data.url),
        authorisation_confirmed=True,
        scope=data.scope,
        status="active"
    )

    db.add(target)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        duplicate = db.scalar(
            select(Target).where(
                Target.url == str(data.url),
                Target.user_id == user.id
            )
        )
        if duplicate is not None:
            raise HTTPException(409, "Target already exists")
        raise

    db.refresh(target)

    return target


@router.get("/", response_model=list[TargetResponse])
def list_targets(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return db.scalars(
        select(Target).where(Target.user_id == user.id)
    ).all()


@router.get("/{target_id}", response_model=TargetResponse)
def get_target(
    target_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    target = db.scalar(
        select(Target).where(
            Target.id == target_id,
            Target.user_id == user.id
        )
    )

    if target is None:
        raise HTTPException(404, "Target not found")

    return target


@router.delete("/{target_id}")
def archive_target(
    target_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    if user.is_demo:
        raise HTTPException(403, "The public demo target cannot be archived.")
    target = db.scalar(
        select(Target).where(
            Target.id == target_id,
            Target.user_id == user.id
        )
    )

    if target is None:
        raise HTTPException(404, "Target not found")

    target.status = "archived"
    db.commit()

    return {"message": "Target archived successfully"}
