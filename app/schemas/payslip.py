from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class PayslipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    run_id: str
    employee_id: str

    earned_fixed_pay: Decimal
    overtime_pay: Decimal
    variable_pay: Decimal
    gross_pay: Decimal

    pf_employee: Decimal
    esi_employee: Decimal
    professional_tax: Decimal
    tds: Decimal
    other_deductions: Decimal
    total_deductions: Decimal

    net_pay: Decimal
