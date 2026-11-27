from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class MetricCreate(BaseModel):
    """Schema for recording a new metric data point."""

    service: str
    metric_name: str
    value: float


class MetricResponse(BaseModel):
    """Schema returned when reading a metric."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    service: str
    metric_name: str
    value: float
    timestamp: str


class HealthSummary(BaseModel):
    """Aggregated health overview of the system."""

    total_incidents: int
    by_severity: dict = Field(default_factory=dict)
    by_status: dict = Field(default_factory=dict)
    services: list[dict] = Field(default_factory=list)
