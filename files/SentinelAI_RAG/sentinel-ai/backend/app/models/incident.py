from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class IncidentCreate(BaseModel):
    """Schema for creating a new incident."""

    title: str
    description: str = ""
    severity: Literal["critical", "high", "medium", "low"]
    service: str = ""
    source: str = "manual"


class IncidentUpdate(BaseModel):
    """Schema for updating an existing incident (all fields optional)."""

    status: Optional[Literal["detected", "investigating", "mitigating", "resolved"]] = None
    root_cause: Optional[str] = None
    remediation: Optional[str] = None


class IncidentResponse(BaseModel):
    """Schema returned when reading an incident."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    severity: str
    status: str
    source: str
    root_cause: str
    remediation: str
    service: str
    created_at: str
    updated_at: str
    resolved_at: str


class IncidentEventCreate(BaseModel):
    """Schema for creating a timeline event."""

    event_type: str
    description: str = ""
    metadata: dict = Field(default_factory=dict)


class IncidentEventResponse(BaseModel):
    """Schema returned when reading a timeline event."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    event_type: str
    description: str
    metadata: dict
    created_at: str
