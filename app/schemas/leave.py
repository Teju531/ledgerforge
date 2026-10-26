from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class LeaveApplyRequest(BaseModel):
    employee_id: str = Field(min_length=1, max_length=10)
    leave_type_code: str = Field(min_length=1, max_length=20)
    start_date: date
    end_date: date
    reason: str | None = Field(default=None, max_length=500)


class LeaveDecisionRequest(BaseModel):
    approver_id: str = Field(min_length=1, max_length=10)


class LeaveResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    leave_request_id: str
    employee_id: str
    leave_type_code: str
    start_date: date
    end_date: date
    days: float
    reason: str | None
    status: str
    applied_on: date
    approver_id: str | None
    decided_on: date | None
