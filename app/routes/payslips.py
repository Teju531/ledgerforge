from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.dependencies_auth import (
    get_current_employee,
    can_access_payslip,
)
from app.models.employee import Employee
from app.models.payroll import PayrollItem, PayrollRun
from app.schemas.payslip import PayslipResponse
from app.services.payslip_pdf_service import generate_payslip_pdf

router = APIRouter(prefix="/payslips", tags=["Payslips"])


def authorize_payslip_access(
    employee_id: str,
    current_employee: Employee,
    db: Session,
) -> None:
    """Allow access only to the payslip owner or an HR employee."""
    if not can_access_payslip(employee_id, current_employee, db):
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this payslip",
        )


@router.get("/{employee_id}/{run_id}", response_model=PayslipResponse)
def read_payslip(
    employee_id: str,
    run_id: str,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    # Check authorization before looking up payslip data.
    authorize_payslip_access(employee_id, current_employee, db)

    payroll_run = db.get(PayrollRun, run_id)

    if payroll_run is None:
        raise HTTPException(
            status_code=404,
            detail="Payroll run not found",
        )

    payroll_item = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.employee_id == employee_id,
            PayrollItem.run_id == run_id,
        )
        .first()
    )

    if payroll_item is None:
        raise HTTPException(
            status_code=404,
            detail="Payslip not found for this employee and payroll run",
        )

    return {
        "run_id": payroll_item.run_id,
        "employee_id": payroll_item.employee_id,
        "earned_fixed_pay": payroll_item.earned_fixed_pay,
        "overtime_pay": payroll_item.overtime_pay,
        "variable_pay": payroll_item.variable_pay,
        "gross_pay": payroll_item.gross_pay,
        "pf_employee": payroll_item.pf_employee,
        "esi_employee": payroll_item.esi_employee,
        "professional_tax": payroll_item.professional_tax,
        "tds": payroll_item.tds,
        "other_deductions": payroll_item.other_deductions,
        "total_deductions": payroll_item.total_deductions,
        "net_pay": payroll_item.net_pay,
    }


@router.get("/{employee_id}/{run_id}/pdf")
def download_payslip_pdf(
    employee_id: str,
    run_id: str,
    db: Session = Depends(get_db),
    current_employee: Employee = Depends(get_current_employee),
):
    # Check authorization before looking up payslip data.
    authorize_payslip_access(employee_id, current_employee, db)

    payroll_run = db.get(PayrollRun, run_id)

    if payroll_run is None:
        raise HTTPException(
            status_code=404,
            detail="Payroll run not found",
        )

    payroll_item = (
        db.query(PayrollItem)
        .filter(
            PayrollItem.employee_id == employee_id,
            PayrollItem.run_id == run_id,
        )
        .first()
    )

    if payroll_item is None:
        raise HTTPException(
            status_code=404,
            detail="Payslip not found for this employee and payroll run",
        )

    employee = (
        db.query(Employee)
        .filter(Employee.employee_id == employee_id)
        .first()
    )

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    pdf_bytes = generate_payslip_pdf(
        payroll_item=payroll_item,
        payroll_run=payroll_run,
        employee_name=employee.full_name,
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="payslip_{employee_id}_{run_id}.pdf"'
            )
        },
    )
