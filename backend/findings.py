from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from dependencies import get_db, get_current_user
from demo import enforce_quota, MAX_UPDATES
from models import Finding, Scan, Target, Remediation, User
from schemas import (
    FindingResponse,
    FindingWithContext,
    FindingDetailResponse,
    FindingStatusUpdate,
    RemediationResponse
)

router = APIRouter(prefix="/findings", tags=["Findings"])


def finding_query(user_id):
    return (
        select(Finding, Scan, Target)
        .join(Scan, Finding.scan_id == Scan.id)
        .join(Target, Scan.target_id == Target.id)
        .where(
            Scan.user_id == user_id,
            Target.user_id == user_id
        )
    )


def get_owned_finding(db, finding_id, user_id):
    row = db.execute(
        finding_query(user_id).where(Finding.id == finding_id)
    ).first()

    if row is None:
        raise HTTPException(404, "Finding not found")

    return row


def build_context(finding, scan, target):
    return FindingWithContext(
        **FindingResponse.model_validate(finding).model_dump(),
        target_id=target.id,
        target_name=target.name,
        target_url=target.url,
        assessment_mode=scan.assessment_mode
    )


def build_detail(db, finding, scan, target, user_id):
    history = db.scalars(
        select(Remediation).where(
            Remediation.finding_id == finding.id,
            Remediation.user_id == user_id
        ).order_by(Remediation.id.desc())
    ).all()

    return FindingDetailResponse(
        **build_context(finding, scan, target).model_dump(),
        remediation_history=[
            RemediationResponse.model_validate(record)
            for record in history
        ]
    )


@router.get("/", response_model=list[FindingWithContext])
def list_findings(
    severity: str | None = None,
    status: str | None = None,
    scan_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    query = finding_query(user.id)

    if severity:
        query = query.where(Finding.severity == severity)

    if status:
        query = query.where(Finding.status == status)

    if scan_id:
        query = query.where(Finding.scan_id == scan_id)

    rows = db.execute(query.order_by(Finding.id.desc())).all()

    return [
        build_context(finding, scan, target)
        for finding, scan, target in rows
    ]


@router.get("/{finding_id}", response_model=FindingDetailResponse)
def get_finding(
    finding_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    finding, scan, target = get_owned_finding(
        db, finding_id, user.id
    )

    return build_detail(
        db, finding, scan, target, user.id
    )


@router.patch(
    "/{finding_id}/status",
    response_model=FindingDetailResponse
)
def update_finding_status(
    finding_id: int,
    data: FindingStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    finding, scan, target = get_owned_finding(
        db, finding_id, user.id
    )

    enforce_quota(db, user, Remediation, Remediation.user_id == user.id, MAX_UPDATES)
    if user.is_demo and data.notes:
        raise HTTPException(400, "Free-text notes are disabled in the public demo.")
    finding.status = data.status

    record = Remediation(
        finding_id=finding.id,
        user_id=user.id,
        status=data.status,
        notes=data.notes
    )

    db.add(record)
    db.commit()
    db.refresh(finding)

    return build_detail(
        db, finding, scan, target, user.id
    )
