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
