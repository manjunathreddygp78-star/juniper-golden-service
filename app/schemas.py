from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class MemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    golden_id: str
    source_member_id: str
    first_name: str
    last_name: str
    sex: Optional[str] = None
    birth_year: Optional[int] = None
    preferred_language: Optional[str] = None
    phone: Optional[str] = None
    care_manager: Optional[str] = None
    risk_level: Optional[str] = None
    open_gaps: list[str] = Field(default_factory=list)
    last_contact_at: Optional[datetime] = None
    last_contact_outcome: Optional[str] = None
    outreach_consent: str
    enrollment_status: str


class MemberListResponse(BaseModel):
    total: int
    items: list[MemberResponse]


class OutreachOutcomeCreate(BaseModel):
    outcome: str = Field(min_length=1, max_length=50)
    notes: Optional[str] = Field(default=None, max_length=1000)


class OutreachOutcomeResponse(BaseModel):
    id: int
    source_member_id: str
    outcome: str
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
