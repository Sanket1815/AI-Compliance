from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RuleDefinition(BaseModel):
    id: str = Field(..., description="Unique rule identifier e.g. SEC-001")
    name: str
    description: str
    severity: str = Field(..., pattern="^(critical|high|medium|low|info)$")
    rule_type: str = Field(
        ...,
        pattern="^(must_contain|must_not_contain|format_check|cross_reference|completeness)$",
    )
    detection_prompt: str
    applies_to_sections: List[str] = Field(default_factory=lambda: ["*"])
    auto_remediation_hint: str = ""
    tags: List[str] = Field(default_factory=list)


class RulebookCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    description: Optional[str] = None
    rules: List[RuleDefinition]
    is_default: bool = False


class RulebookUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=256)
    description: Optional[str] = None
    rules: Optional[List[RuleDefinition]] = None
    is_default: Optional[bool] = None


class RulebookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: Optional[str] = None
    rules: List[RuleDefinition]
    version: int
    is_default: bool
    created_at: datetime
    updated_at: datetime


class RulebookListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: Optional[str] = None
    version: int
    is_default: bool
    rule_count: int = 0
    created_at: datetime
    updated_at: datetime
