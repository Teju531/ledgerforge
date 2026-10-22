from datetime import date
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

class EmployeeCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    employee_id: str = Field(min_length=1, max_length=10)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    work_email: EmailStr

    gender: str = Field(min_length=1, max_length=20)
    date_of_birth: date
    hire_date: date

    employment_status: str = Field(min_length=1, max_length=30)
    employment_type: str = Field(min_length=1, max_length=30)

    department_id: str = Field(min_length=1, max_length=10)
    role_id: str = Field(min_length=1, max_length=10)
    manager_id: str | None = Field(default=None, max_length=10)

    work_location: str = Field(min_length=1, max_length=100)
    work_mode: str = Field(min_length=1, max_length=20)
    highest_education: str = Field(min_length=1, max_length=150)

    prior_experience_years: float = Field(ge=0)
    career_gap_months: int = Field(ge=0)
    commute_distance_km: float = Field(ge=0)

    pf_applicable: str = Field(min_length=1, max_length=1)
    esi_applicable: str = Field(min_length=1, max_length=1)
    notice_period_days: int = Field(ge=0)


class EmployeeUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    work_email: EmailStr | None = None

    department_id: str | None = Field(default=None, min_length=1, max_length=10)
    role_id: str | None = Field(default=None, min_length=1, max_length=10)
    manager_id: str | None = Field(default=None, max_length=10)

    @model_validator(mode="after")
    def reject_null_required_fields(self):
        for field in (
            "first_name",
            "last_name",
            "work_email",
            "department_id",
            "role_id",
        ):
            if (
                field in self.model_fields_set
                and getattr(self, field) is None
            ):
                raise ValueError(f"{field} cannot be null")

        return self


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: str
    first_name: str
    last_name: str
    full_name: str
    work_email: str

    department_id: str
    role_id: str
    manager_id: str | None

    hire_date: date
    exit_date: date | None
