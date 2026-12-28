from datetime import datetime
from pydantic import BaseModel, ConfigDict, HttpUrl, Field
from pydantic import field_validator


class TargetCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=150)
    url: HttpUrl
    authorisation_confirmed: bool
    scope: str = Field(default="/", max_length=1024)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value):
        if value.username or value.password:
            raise ValueError("URL credentials are not allowed")

        if value.query is not None or value.fragment is not None:
            raise ValueError("Remove URL queries and fragments")

        return value

    @field_validator("scope")
    @classmethod
    def validate_scope(cls, value):
        if not value.startswith("/") or value.startswith("//"):
            raise ValueError("Scope must be a relative URL path")

        if any(char in value for char in ("?", "#", "\\")):
            raise ValueError("Invalid scope")

        return value


class TargetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str
    authorisation_confirmed: bool
    scope: str | None
    status: str
    created_at: datetime | None

from typing import Literal


class ScanCreate(BaseModel):
    target_id: int = Field(gt=0)
    profile: Literal["needs_review", "hardened"] = "needs_review"


class FindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scan_id: int
    title: str
    category: str
    severity: str
    classification: str
    description: str
    evidence: str
    impact: str
    remediation: str
    reference: str | None
    status: str
    created_at: datetime | None


class ScanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_id: int
    status: str
    assessment_mode: str
    started_at: datetime | None
    completed_at: datetime | None
    total_findings: int
    error_message: str | None


class ScanDetailResponse(ScanResponse):
    findings: list[FindingResponse]

class FindingStatusUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved"]
    notes: str | None = Field(default=None, max_length=2000)


class RemediationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    finding_id: int
    status: str
    notes: str | None
    updated_at: datetime | None


class FindingWithContext(FindingResponse):
    target_id: int
    target_name: str
    target_url: str
    assessment_mode: str


class FindingDetailResponse(FindingWithContext):
    remediation_history: list[RemediationResponse]

class FindingStatusUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved"]
    notes: str | None = Field(default=None, max_length=2000)


class RemediationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    finding_id: int
    status: str
    notes: str | None
    updated_at: datetime | None


class FindingWithContext(FindingResponse):
    target_id: int
    target_name: str
    target_url: str
    assessment_mode: str


class FindingDetailResponse(FindingWithContext):
    remediation_history: list[RemediationResponse]
