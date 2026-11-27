from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class RunbookCreate(BaseModel):
    """Schema for creating a new runbook."""

    title: str
    content: str
    category: str = "general"
    tags: list[str] = Field(default_factory=list)


class RunbookResponse(BaseModel):
    """Schema returned when reading a runbook."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    content: str
    category: str
    tags: list[str]
    created_at: str
    updated_at: str
