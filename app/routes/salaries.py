from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.services.salary_service import (
    get_structure,
    get_revision_history,
)

router = APIRouter(prefix="/salary", tags=["Salary"])


@router.get("/{employee_id}/structure")
def read_salary_structure(
    employee_id: str,
    effective_date: date = Query(...),
    db: Session = Depends(get_db),
):
    try:
        structures = get_structure(db, employee_id, effective_date)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if not structures:
        raise HTTPException(
            status_code=404,
            detail="No salary structure found for this employee on the requested date",
        )

    return {
        "employee_id": employee_id,
        "effective_date": effective_date,
        "components": [
            {
                "structure_id": item.structure_id,
                "component_id": item.component_id,
                "component_name": item.component_name,
                "component_type": item.component_type,
                "monthly_amount": item.monthly_amount,
                "effective_from": item.effective_from,
                "effective_to": item.effective_to,
                "revision_id": item.revision_id,
            }
            for item in structures
        ],
    }


@router.get("/{employee_id}/history")
def read_salary_revision_history(
    employee_id: str,
    db: Session = Depends(get_db),
):
    try:
        history = get_revision_history(db, employee_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {
        "employee_id": employee_id,
        "history": [
            {
                "revision_id": item.revision_id,
                "effective_from": item.effective_from,
                "revision_reason": item.revision_reason,
                "previous_annual_fixed": item.previous_annual_fixed,
                "new_annual_fixed": item.new_annual_fixed,
                "pct_change": item.pct_change,
                "role_id_after": item.role_id_after,
                "approved_by": item.approved_by,
            }
            for item in history
        ],
    }
