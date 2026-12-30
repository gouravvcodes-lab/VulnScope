from dataclasses import asdict
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from dependencies import get_db, get_current_user
from models import Target, Scan, Finding, User
from schemas import (
    ScanCreate, ScanResponse,
    ScanDetailResponse, FindingResponse
)
from scanner.engine import run_assessment
from demo import enforce_quota, MAX_SCANS

router = APIRouter(prefix="/scans", tags=["Scans"])


def build_scan_detail(db, scan):
    findings = db.scalars(
        select(Finding).where(
            Finding.scan_id == scan.id
        )
    ).all()

    return ScanDetailResponse(
        **ScanResponse.model_validate(scan).model_dump(),
        findings=[
            FindingResponse.model_validate(f)
            for f in findings
        ]
    )


@router.post("/", response_model=ScanDetailResponse, status_code=201)
def create_scan(
    data: ScanCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    target = db.scalar(
        select(Target).where(
            Target.id == data.target_id,
            Target.user_id == user.id
        )
    )

    if target is None:
        raise HTTPException(404, "Target not found")

    if not target.authorisation_confirmed or target.status != "active":
        raise HTTPException(409, "Target is not eligible")

    enforce_quota(db, user, Scan, Scan.user_id == user.id, MAX_SCANS)
    scan = Scan(
        target_id=target.id,
        user_id=user.id,
        status="running",
        assessment_mode=f"fixture:{data.profile}",
        started_at=datetime.now(timezone.utc)
    )

    db.add(scan)
    if user.is_demo:
        db.flush()
    else:
        db.commit()
        db.refresh(scan)

    scan_id = scan.id

    try:
        results = run_assessment(data.profile)

        for result in results:
            finding = Finding(
                scan_id=scan.id,
                **asdict(result)
            )
            db.add(finding)

        scan.total_findings = len(results)
        scan.status = "completed"
        scan.completed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(scan)

    except Exception:
        db.rollback()
        if user.is_demo:
            raise HTTPException(500, "Assessment processing failed")

        scan = db.get(Scan, scan_id)
        scan.status = "failed"
        scan.error_message = "Assessment processing failed"
        scan.completed_at = datetime.now(timezone.utc)

        db.commit()
        raise HTTPException(500, "Assessment processing failed")

    return build_scan_detail(db, scan)


@router.get("/", response_model=list[ScanResponse])
def list_scans(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return db.scalars(
        select(Scan).where(
            Scan.user_id == user.id
        ).order_by(Scan.id.desc())
    ).all()


@router.get("/{scan_id}", response_model=ScanDetailResponse)
def get_scan(
    scan_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    scan = db.scalar(
        select(Scan).where(
            Scan.id == scan_id,
            Scan.user_id == user.id
        )
    )

    if scan is None:
        raise HTTPException(404, "Assessment not found")

    return build_scan_detail(db, scan)
