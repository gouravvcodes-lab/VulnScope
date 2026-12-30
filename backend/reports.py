from collections import Counter
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from dependencies import get_db, get_current_user
from demo import enforce_quota, MAX_REPORTS
from models import User, Target, Scan, Finding, Report

router = APIRouter(prefix="/reports", tags=["Reports"])

REPORT_DIR = Path(__file__).resolve().parent / "report_files"


def clean(value):
    text = str(value) if value is not None else "Not available"
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    return escape(text).replace("\n", "<br/>")


def build_pdf(target, scan, findings):
    buffer = BytesIO()
    styles = getSampleStyleSheet()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=42,
        leftMargin=42,
        topMargin=42,
        bottomMargin=48,
        title=f"VulnScope Assessment {scan.id}"
    )

    story = []

    def add(value, style="BodyText"):
        story.append(Paragraph(clean(value), styles[style]))
        story.append(Spacer(1, 7))

    def field(label, value):
        story.append(Paragraph(
            f"<b>{label}:</b> {clean(value)}",
            styles["BodyText"]
        ))
        story.append(Spacer(1, 6))

    add("VulnScope", "Title")
    add("Security Assessment Report", "Heading1")

    field("Target", target.name)
    field("URL", target.url)
    field("Assessment ID", scan.id)
    field("Assessment mode", scan.assessment_mode)
    field("Completed at", scan.completed_at)

    add("Assessment scope and limitations", "Heading2")
    add(
        "This report is based on controlled fixture observations. "
        "It does not establish that a real website was scanned or "
        "that any vulnerability has been independently confirmed."
    )

    add("Severity Summary", "Heading2")

    counts = Counter(f.severity for f in findings)

    rows = [["Severity", "Findings"]]

    for severity in ["critical", "high", "medium", "low", "informational"]:
        rows.append([severity.title(), counts.get(severity, 0)])

    rows.append(["Total", len(findings)])

    table = Table(rows, colWidths=[200, 90], hAlign="LEFT")

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#142D42")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.whitesmoke, colors.white
        ]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(table)
    story.append(Spacer(1, 18))

    add("Detailed Findings", "Heading1")

    if not findings:
        add("No findings were recorded for this assessment.")

    for item in findings:
        add(f"{item.id}. {item.title}", "Heading2")
        field("Severity", item.severity)
        field("Category", item.category)
        field("Classification", item.classification)
        field("Remediation status", item.status)
        field("Description", item.description)
        field("Evidence", item.evidence)
        field("Potential impact", item.impact)
        field("Recommended remediation", item.remediation)
        field("Security reference", item.reference)
        story.append(Spacer(1, 12))

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(42, 28, "VulnScope | Fixture assessment")
        canvas.drawRightString(A4[0] - 42, 28, f"Page {doc.page}")

    document.build(story, onFirstPage=footer, onLaterPages=footer)

    return buffer.getvalue()


@router.get("/")
def list_reports(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    rows = db.execute(
        select(Report, Target)
        .select_from(Report)
        .join(Scan, Scan.id == Report.scan_id)
        .join(Target, Target.id == Scan.target_id)
        .where(Scan.user_id == user.id, Target.user_id == user.id)
        .order_by(Report.id.desc())
    ).all()

    return [
        {
            "id": report.id,
            "scan_id": report.scan_id,
            "target_name": target.name,
            "generated_at": report.generated_at
        }
        for report, target in rows
    ]


@router.get("/assessments")
def list_assessments(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    rows = db.execute(
        select(Scan, Target)
        .join(Target, Target.id == Scan.target_id)
        .where(
            Scan.user_id == user.id,
            Target.user_id == user.id,
            Scan.status == "completed"
        )
        .order_by(Scan.id.desc())
    ).all()

    return [
        {
            "scan_id": scan.id,
            "target_name": target.name,
            "assessment_mode": scan.assessment_mode
        }
        for scan, target in rows
    ]


@router.post("/scans/{scan_id}/pdf")
def create_report(
    scan_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    row = db.execute(
        select(Scan, Target)
        .join(Target, Target.id == Scan.target_id)
        .where(
            Scan.id == scan_id,
            Scan.user_id == user.id,
            Target.user_id == user.id
        )
    ).one_or_none()

    if row is None:
        raise HTTPException(404, "Assessment not found")

    scan, target = row

    if scan.status != "completed":
        raise HTTPException(409, "Assessment is not complete")

    findings = db.scalars(
        select(Finding)
        .where(Finding.scan_id == scan.id)
        .order_by(Finding.id)
    ).all()

    enforce_quota(
        db, user, Report,
        Report.scan_id.in_(select(Scan.id).where(Scan.user_id == user.id)),
        MAX_REPORTS,
    )
    pdf = build_pdf(target, scan, findings)

    if user.is_demo:
        # Cloud service filesystems are ephemeral. Store bounded demo PDFs
        # with their metadata in the managed database instead.
        report = Report(scan_id=scan.id, file_reference=f"{uuid.uuid4().hex}.pdf", pdf_data=pdf)
        db.add(report)
        db.commit()
        db.refresh(report)
        return Response(
            content=pdf, status_code=201, media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="vulnscope-assessment-{scan.id}-report-{report.id}.pdf"'}
        )

    REPORT_DIR.mkdir(exist_ok=True)
    filename = f"{uuid.uuid4().hex}.pdf"
    path = REPORT_DIR / filename

    with path.open("xb") as file:
        file.write(pdf)

    report = Report(scan_id=scan.id, file_reference=filename)
    db.add(report)

    try:
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise

    db.refresh(report)

    return FileResponse(
        path,
        status_code=201,
        media_type="application/pdf",
        filename=f"vulnscope-assessment-{scan.id}-report-{report.id}.pdf",
        headers={"Cache-Control": "no-store"}
    )


@router.get("/{report_id}/pdf")
def download_report(
    report_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    report = db.scalar(
        select(Report)
        .join(Scan, Scan.id == Report.scan_id)
        .join(Target, Target.id == Scan.target_id)
        .where(
            Report.id == report_id,
            Scan.user_id == user.id,
            Target.user_id == user.id
        )
    )

    if report is None:
        raise HTTPException(404, "Report not found")

    if report.pdf_data is not None:
        return Response(
            content=report.pdf_data, media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="vulnscope-report-{report.id}.pdf"'}
        )

    if not re.fullmatch(r"[0-9a-f]{32}\.pdf", report.file_reference):
        raise HTTPException(404, "Report file not found")

    path = REPORT_DIR / report.file_reference

    if not path.is_file():
        raise HTTPException(404, "Report file not found")

    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"vulnscope-report-{report.id}.pdf",
        headers={"Cache-Control": "no-store"}
    )
