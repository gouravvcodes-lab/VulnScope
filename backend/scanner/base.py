from dataclasses import dataclass


@dataclass
class FindingDraft:
    title: str
    category: str
    severity: str
    description: str
    evidence: str
    impact: str
    remediation: str
    reference: str | None = None
    classification: str = "observed_weakness"
