from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from dependencies import get_db, get_current_user
from models import Target, Scan, Finding, User
from schemas import TargetResponse, ScanResponse
from findings import build_context

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard")
def dashboard(
    scan_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    targets = db.scalars(
        select(Target).where(Target.user_id == user.id)
    ).all()

    scan_rows = db.execute(
        select(Scan, Target)
        .join(Target, Scan.target_id == Target.id)
        .where(
            Scan.user_id == user.id,
            Target.user_id == user.id
        )
        .order_by(Scan.id.desc())
    ).all()

    completed = [
        row for row in scan_rows
        if row[0].status == "completed"
    ]

    selected = next(
        (row for row in completed if row[0].id == scan_id),
        None
    ) if scan_id is not None else (
        completed[0] if completed else None
    )

    if scan_id is not None and selected is None:
        raise HTTPException(404, "Completed assessment not found")

    severity_counts = {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "informational": 0
    }

    status_counts = {
        "open": 0,
        "in_progress": 0,
        "resolved": 0
    }

    findings = []
    selected_scan = None

    if selected:
        scan, target = selected

        selected_scan = {
            **ScanResponse.model_validate(scan).model_dump(),
            "target_name": target.name
        }

        records = db.scalars(
            select(Finding).where(Finding.scan_id == scan.id)
        ).all()

        for finding in records:
            severity_counts[finding.severity] += 1
            status_counts[finding.status] += 1
            findings.append(build_context(finding, scan, target))

    return {
        "status": "online",
        "database": "Connected",
        "summary": {
            "targets": len(targets),
            "active_targets": sum(t.status == "active" for t in targets),
            "scans": len(scan_rows),
            "completed_scans": len(completed),
            "findings": len(findings)
        },
        "severity_counts": severity_counts,
        "status_counts": status_counts,
        "selected_scan": selected_scan,
        "targets": [
            TargetResponse.model_validate(t) for t in targets
        ],
        "history": [
            {
                **ScanResponse.model_validate(s).model_dump(),
                "target_name": t.name
            }
            for s, t in scan_rows
        ],
        "findings": findings
    }
