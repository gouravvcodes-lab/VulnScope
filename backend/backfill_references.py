from sqlalchemy import select
from sqlalchemy.orm import Session

from database import engine
from models import Finding, Scan
from scanner.intelligence import REFERENCES, POTENTIAL_RISKS

with Session(engine) as db:
    findings = db.scalars(
        select(Finding)
        .join(Scan, Finding.scan_id == Scan.id)
        .where(Scan.assessment_mode.like("fixture:%"))
    ).all()

    count = 0

    for finding in findings:
        changed = False

        if not finding.reference and finding.title in REFERENCES:
            finding.reference = REFERENCES[finding.title]
            changed = True

        if finding.title in POTENTIAL_RISKS and finding.classification != "potential_risk":
            finding.classification = "potential_risk"
            changed = True

        if changed:
            count += 1

    db.commit()

    print("Findings enriched:", count)
