# FastAPI routing, dependency injection, HTTP status exceptions, and binary response handling
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

# Local database session provider and authentication dependencies
from app.dependencies import get_db
from app.dependencies_auth import get_current_user, can_access_payslip

# Application domain ORM models
from app.models.employee import Employee
from app.models.user import User
from app.models.payroll import PayrollItem, PayrollRun

# Pydantic schemas for data serialization and PDF generation service
from app.schemas.payslip import PayslipResponse
from app.services.payslip_pdf_service import generate_payslip_pdf

# Initialize FastAPI router for payslip retrieval and PDF downloads
router = APIRouter(prefix="/payslips", tags=["Payslips"])


def authorize_payslip_access(
    employee_id: str,
    current_user: User,
    db: Session,
) -> None:
    """
    Enforce Role-Based Access Control (RBAC) on individual employee payslips.

    Permits ADMIN and HR users to view any record, while restricting regular
    EMPLOYEE accounts strictly to their own payslip information.
    """
    if not can_access_payslip(employee_id, current_user, db):
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this payslip",
        )


@router.get("/{employee_id}/{run_id}", response_model=PayslipResponse)
def read_payslip(
    employee_id: str,
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Retrieve structured JSON breakdown of an employee's payslip for a specific payroll run.
    """
    # Enforce authorization checks before database inspection
    authorize_payslip_access(employee_id, current_user, db)

    # Verify that the designated payroll batch exists
    payroll_run = db.get(PayrollRun, run_id)

    if payroll_run is None:
        raise HTTPException(
            status_code=404,
            detail="Payroll run not found",
        )

    # Query the employee's line-item payslip within the batch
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

    # Map payroll metrics to response payload schema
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Generate and stream a downloadable PDF version of the employee's monthly payslip.
    """
    # Enforce authorization checks before generating artifacts
    authorize_payslip_access(employee_id, current_user, db)

    # Validate payroll run batch existence
    payroll_run = db.get(PayrollRun, run_id)

    if payroll_run is None:
        raise HTTPException(
            status_code=404,
            detail="Payroll run not found",
        )

    # Validate individual payslip record existence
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

    # Fetch employee profile to populate demographic and name headers on the document
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # Build binary PDF document via rendering service
    pdf_bytes = generate_payslip_pdf(
        payroll_item=payroll_item,
        payroll_run=payroll_run,
        employee_name=employee.full_name,
    )

    # Stream binary response with standard attachment download header
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="payslip_{employee_id}_{run_id}.pdf"'
            )
        },
    )