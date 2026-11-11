from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import List, Optional
from datetime import datetime
from app.models.complaint import ComplaintCategory, ComplaintStatus
from app.schemas.attachment import AttachmentResponse


class ComplaintCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str = Field(min_length=1, max_length=10000)
    category: ComplaintCategory
    department_id: Optional[int] = None

    @field_validator("title", "description")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class ComplaintOut(BaseModel):
    id: int
    title: str
    description: str
    category: ComplaintCategory
    status: ComplaintStatus
    student_id: int
    assigned_to: Optional[int] = None
    department_id: Optional[int] = None
    priority_score: int
    severity_score: float
    impact_score: int
    aging_score: int
    priority_level: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("priority_level", mode="before")
    @classmethod
    def enum_to_value(cls, value):
        return getattr(value, "value", value)


class AssignComplaint(BaseModel):
    staff_id: int = Field(gt=0)


class UpdateComplaintStatus(BaseModel):
    new_status: ComplaintStatus
    remarks: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("remarks")
    @classmethod
    def normalize_remarks(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return value.strip() or None


class StatusHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    complaint_id: int
    old_status: Optional[ComplaintStatus] = None
    new_status: ComplaintStatus
    remarks: Optional[str] = None
    changed_by: int
    changed_by_name: Optional[str] = None
    changed_at: datetime


class ComplaintRatingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    staff_id: int
    rating: int
    feedback: Optional[str] = None
    created_at: datetime


class ComplaintDetailOut(ComplaintOut):
    student_name: Optional[str] = None
    assignee_name: Optional[str] = None
    department_name: Optional[str] = None
    status_history: List[StatusHistoryOut] = Field(default_factory=list)
    attachments: List[AttachmentResponse] = Field(default_factory=list)
    rating: Optional[ComplaintRatingOut] = None
